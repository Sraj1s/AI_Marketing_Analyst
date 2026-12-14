"""Offline baseline for the December campaign dataset."""
import csv
from experiments import propose, wilson
from decimal import Decimal
import json
import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset"


def connect():
    db = sqlite3.connect(":memory:", uri=True)
    db.row_factory = sqlite3.Row
    for i, name in enumerate(("ads", "case_scopes", "delivery_report", "outcome_reports",
                              "secondary_reports", "ad_limits", "ab_tests", "video_segment_metrics")):
        db.execute(f"ATTACH ? AS db{i}", ((DATA / (name+".sqlite")).as_uri()+"?mode=ro",))
    return db


def latest(db, table, delivery, field, value, cutoff):
    return db.execute(f"""SELECT * FROM {table} WHERE delivery_id=? AND {field}=?
        AND reported_on<=? ORDER BY reported_on DESC, rowid DESC LIMIT 1""",
        (delivery, value, cutoff)).fetchone()


def status(row, cutoff):
    if not row:
        return "unavailable"
    if row["settles_on"] and row["settles_on"] > cutoff:
        return "pending"
    return "confirmed"


def decide(db, r, brief):
    case, cutoff, goal = r["case_id"], r["as_of"], r["objective"]
    left = float(r["budget_usd"])
    op, threshold = r["secondary_operator"], float(r["secondary_limit_pct"])
    terms = dict((ad, float(v)) for v, ad in re.findall(
        r'\$([\d.]+) (?:per qualifying unit )?for (ad_\d+)', r["question"]))
    minimum = re.search(r'at least (\d+) confirmed outcomes', r["question"], re.I)
    refs = {case: f"{goal}, ${left:g} available through evidence cutoff {cutoff}"}
    refs[r["campaign_id"]] = brief.splitlines()[0].lstrip("# ")
    block = "No partial blocks" in r["question"] or "full-budget alternatives" in r["question"]
    metrics, candidates, allocations, reasons = [], [], [], []
    tests = defaultdict(list)
    windows = []
    room = {}
    rows = db.execute("""SELECT * FROM case_scopes JOIN delivery_report USING(scope_id)
        JOIN ads USING(ad_id) WHERE case_id=? AND campaign_id=? AND eligible=1
        AND ad_source='campaign' AND delivery_date<=? ORDER BY delivery_id""",
        (case, r["campaign_id"], cutoff))
    for d in rows:
        sid, ad, did = d["scope_id"], d["ad_id"], d["delivery_id"]
        spend = d["spend_usd"]
        room[sid] = d["max_spend_usd"] if d["max_spend_usd"] is not None else left
        refs[sid] = f'{d["region"]}, {d["channel"]}, eligible, ceiling ${room[sid]:g}'
        refs[did] = f'{ad} in {sid} spent ${spend:g} on {d["delivery_date"]}'
        out = latest(db, "outcome_reports", did, "event", r["success_event"], cutoff)
        sec = latest(db, "secondary_reports", did, "metric", r["secondary_metric"], cutoff)
        ps, ss = status(out, cutoff), status(sec, cutoff)
        n = out["count"] if ps == "confirmed" and out["stage"] == "outcome" else None
        rate = passed = primary = score = None
        if ss == "confirmed" and sec["denominator"] and sec["numerator"] is not None:
            rate = 100 * sec["numerator"] / sec["denominator"]
            passed = rate <= threshold if op == "<=" else rate >= threshold
        elif ss == "confirmed":
            ss = "unavailable"
        if out:
            refs[out["report_id"]] = f'{did}: {n} {r["success_event"]} ({ps})'
        if sec:
            if sec["window_days"]:
                windows.append(sec["window_days"])
            refs[sec["report_id"]] = f'{did}: {sec["metric"]} {sec["numerator"]}/{sec["denominator"]} ({ss})'
        limit = db.execute("""SELECT * FROM ad_limits WHERE scope_id=? AND ad_id=?
            AND effective_on<=? AND reported_on<=? ORDER BY effective_on DESC,
            reported_on DESC, rowid DESC LIMIT 1""", (sid, ad, cutoff, cutoff)).fetchone()
        cap = room[sid]
        if limit:
            refs[limit["limit_id"]] = limit["reason"]
            if limit["max_spend_usd"] is not None:
                cap = min(cap, limit["max_spend_usd"])
            if limit["remaining_capacity"] is not None and n:
                cap = min(cap, int(limit["remaining_capacity"] * spend / n * 100)/100)
        if block:
            if not limit or not limit["reason"].startswith("Signed") or cap != limit["max_spend_usd"] or cap > left:
                cap = 0
            elif goal == "net_value":
                signed = re.search(r"Contribution is [$]([0-9.]+) per", limit["reason"])
                if signed:
                    terms[ad] = float(signed[1])
        if n is not None and spend > 0:
            projected = int(Decimal(str(cap)) * n / Decimal(str(spend))) if block else n
            score = projected if block else n / spend
            if goal == "net_value":
                value = terms.get(ad, float(r["outcome_value_usd"] or 0))
                if value:
                    primary = projected * (value - float(r["incentive_cost_usd"] or 0)) - (cap if block else spend)
                    score = primary if block else primary / spend
                else:
                    score = None
            elif goal == "max_confirmed_outcomes":
                primary = projected
            elif n:
                primary = spend / n
        if primary is None and ps == "confirmed":
            ps = "unavailable"
        key = dict(ad_variant_id=ad, scope=dict(scope_id=sid))
        metrics.append(dict(**key, delivery_id=did, spend_usd=spend, qualifying_outcomes=n,
            primary=dict(name=goal, value=primary, status="projected" if block and primary is not None else ps,
                         unit="count" if goal=="max_confirmed_outcomes" else "USD"),
            secondary=dict(name=r["secondary_metric"], value=rate, status=ss,
                           operator=op, limit=threshold, unit="percent", meets_limit=passed,
                           interval_95=wilson(sec["numerator"], sec["denominator"]) if rate is not None else None)))
        if ps == ss == "confirmed":
            for a in db.execute("SELECT * FROM ab_tests WHERE delivery_id=? AND reported_on<=?", (did, cutoff)):
                tests[a["comparison_id"]].append((a, f"{ad}: {primary:.2f}, {rate:.2f}% ({'pass' if passed else 'fail'})"))
        if passed and score and score > 0 and cap > 0 and n >= (int(minimum[1]) if minimum else 1):
            candidates.append((score, did, key, cap, d, primary, rate))

    comparisons = []
    for cid, arms in tests.items():
        total = db.execute("SELECT count(*) FROM ab_tests WHERE comparison_id=? AND reported_on<=?", (cid, cutoff)).fetchone()[0]
        if len(arms) != total or total < 2:
            continue
        refs[cid] = "Reported comparison, descriptive only"
        comparisons.append(dict(status="analyzed", comparison_id=cid,
            arms=[a["arm_id"] for a,_ in arms], varied=[a["changed_element"] for a,_ in arms],
            held_fixed=[arms[0][0]["held_fixed"]],
            finding=f'{goal} and {r["secondary_metric"]}: '+ " vs ".join(x for _,x in arms)))
    used = set()
    creative = []
    for score, did, key, cap, d, primary, rate in sorted(candidates, reverse=True):
        sid, ad = d["scope_id"], d["ad_id"]
        if block and allocations:
            break
        if (sid, ad) in used:
            continue
        amount = round(min(left, room[sid], cap), 2)
        if amount <= 0:
            continue
        used.add((sid, ad))
        left = round(left-amount, 2)
        room[sid] = round(room[sid]-amount, 2)
        allocations.append(dict(**key, allocation_usd=amount))
        reasons.append(f'{d["region"]} {ad}: ${amount:g} based on {goal} {primary:.2f} and {rate:.2f}% {op} {threshold:g}%.')
        if not creative and re.search(r"\b(test|edit|creative change|A/B|experiment)\b", r["question"], re.I):
            rec, proposal = propose(r, d, left, windows, brief)
            refs[ad] = rec["reference"]
            creative.append(rec)
            comparisons.append(proposal)
    if creative:
        # Price the test only after every rollout has consumed its budget.
        proposal["available_usd"] = min(left, proposal["available_usd"])
        price = proposal["estimated_cost_usd"]
        if price is not None:
            proposal["affordable"] = price <= proposal["available_usd"]
            reasons.append(f'Two-arm test costs ${price:g}. Budget check: {proposal["affordable"]}. '
                           f'Readout by deadline under stated assumptions: {proposal["within_deadline"]}.')
    if left:
        reasons.append(f'Hold ${left:g} pending further approval or evidence.')
    return [case, allocations, left, metrics, creative, comparisons,
            [dict(source_id=k, detail=v) for k,v in refs.items()], " ".join(reasons)]


def run(sample=False):
    prefix = "sample_" if sample else ""
    briefs = {}
    for path in (DATA/"campaign_briefs").glob("*.md"):
        body = path.read_text()
        briefs[re.search(r"campaign_\d+", body)[0]] = body
    with closing(connect()) as db, (DATA/(prefix+"marketing_requests.csv")).open() as src, \
            (ROOT/(prefix+"output.csv")).open("w", newline="") as dst:
        writer = csv.writer(dst)
        writer.writerow((DATA/"output.csv").read_text().splitlines()[0].split(","))
        for r in csv.DictReader(src):
            row = decide(db, r, briefs[r["campaign_id"]])
            writer.writerow([json.dumps(x, allow_nan=False) if isinstance(x,list) else x for x in row])


if __name__ == "__main__":
    run()
