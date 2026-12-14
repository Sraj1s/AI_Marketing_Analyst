"""Run from the extracted challenge root. Checks are deliberately narrower than scoring."""
import csv
import json
import sys
from collections import Counter
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from main import ROOT, DATA, connect, run


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def splits(row):
    return sorted((a["scope"]["scope_id"], a["ad_variant_id"], a["allocation_usd"])
                  for a in json.loads(row["allocations_json"]))


def check(db, r, row):
    assert row["case_id"] == r["case_id"]
    for field in row:
        if field.endswith("_json"):
            values = json.loads(row[field])
            assert isinstance(values, list) and all(isinstance(v, dict) for v in values)
    plans = splits(row)
    left = float(row["unallocated_budget_usd"])
    assert left >= 0 and abs(sum(a for _,_,a in plans)+left-float(r["budget_usd"])) < .001
    refs = {a["source_id"] for a in json.loads(row["evidence_refs_json"])}
    assert {r["case_id"], r["campaign_id"]} <= refs
    for table, key in [("secondary_reports","report_id"), ("outcome_reports","report_id"),
                       ("ad_limits","limit_id"), ("ab_tests","comparison_id")]:
        ids = ",".join("?" for _ in refs)
        assert not db.execute(f"SELECT 1 FROM {table} WHERE {key} IN ({ids}) AND reported_on>?",
                              (*refs,r["as_of"])).fetchone()
    spent = Counter()
    for sid, ad, amount in plans:
        spent[sid] += amount
        scope = db.execute("SELECT * FROM case_scopes WHERE case_id=? AND scope_id=?",
                           (r["case_id"],sid)).fetchone()
        assert scope["eligible"] and amount > 0
        assert scope["max_spend_usd"] is None or spent[sid] <= scope["max_spend_usd"]+.001
        limit = db.execute("""SELECT * FROM ad_limits WHERE scope_id=? AND ad_id=?
          AND reported_on<=? AND effective_on<=? ORDER BY effective_on DESC,reported_on DESC,rowid DESC LIMIT 1""",
          (sid,ad,r["as_of"],r["as_of"])).fetchone()
        if limit and limit["max_spend_usd"] is not None:
            assert amount <= limit["max_spend_usd"]+.001
        assert any(m["scope"]["scope_id"] == sid and m["ad_variant_id"] == ad
                   and m["delivery_id"] in refs and m["secondary"]["meets_limit"] is True
                   and m["primary"]["status"] in ("confirmed","projected")
                   for m in json.loads(row["decision_metrics_json"]))
    for c in json.loads(row["comparisons_json"]):
        assert len(c["arms"]) >= 2 and c["held_fixed"] and c["varied"]
        if c["status"] == "analyzed":
            assert c["comparison_id"] in refs


def evaluate():
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks")
    run(True)
    sample = {x["case_id"]: splits(x) for x in read(DATA/"sample_output.csv")}
    actual = {x["case_id"]: splits(x) for x in read(ROOT/"sample_output.csv")}
    assert actual == sample
    run()
    requests = read(DATA/"marketing_requests.csv")
    results = read(ROOT/"output.csv")
    assert len(results) == len(requests) == len({x["case_id"] for x in results})
    assert list(results[0]) == (DATA/"output.csv").read_text().splitlines()[0].split(",")
    verdicts = ["# Structural checks only. Creative interpretation and optimality require review."]
    with closing(connect()) as db:
        for r, row in zip(requests, results):
            check(db, r, row)
            verdicts.append(f'- {r["case_id"]} PASS structural checks, {len(splits(row))} allocations')
    (HERE/"evaluation.md").write_text("\n".join(verdicts)+"\n")
    (HERE/"usage_report.md").write_text(f"Offline Python run, {len(results)} requests. No model providers. "
        "0 calls, 0 input and output tokens, 0 total tokens, $0 estimated inference cost. "
        "Per request 0 tokens and $0. Excludes development.\n")
    print(len(sample), "sample allocations matched.", len(results), "structural checks passed.")


if __name__ == "__main__":
    evaluate()
