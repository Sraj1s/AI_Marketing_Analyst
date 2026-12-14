"""Plan future experiments without subtracting their cost from today's rollout."""
import re
from datetime import date, timedelta
from math import sqrt


def wilson(hits, total):
    if not total or hits is None or not 0 <= hits <= total:
        return None
    p, z = hits / total, 1.96
    center = p + z*z/(2*total)
    margin = z*sqrt(p*(1-p)/total + z*z/(4*total**2))
    return [round(100*(center+s*margin)/(1+z*z/total), 3) for s in (-1,1)]


def propose(r, d, left, windows, brief):
    q = r["question"]
    variants = [
        ("workspace prompt", "prompt", "Publish your first announcement to both channels."),
        ("size cue", "size reminder", "Check your size against the fit guide before ordering."),
        ("larger product crop", "crop", "Enlarge the drink crop by 15% within the same frame."),
        ("cost-ownership", "headline", "Which team owns each AI expense?"),
        ("four eligible phones", "qualifier", "Do you have four eligible phones?"),
        ("compatibility", "opening line", "Check your phone model before choosing a colour."),
        ("booking cue", "booking label", "Book a Kangoo E-Tech test drive."),
    ]
    cue, edit = next(((c,e) for k,c,e in variants if k in q.lower()),
                     ("headline layout", "Move the current headline above the supporting copy."))
    region = re.search(r'test slot in (.+?) using', q)
    arm = re.search(r'\$([\d.]+) of media per arm', q)
    fee = re.search(r'one-time \$([\d.]+) setup', q)
    allowance = re.search(r'Testing allowance.*?USD ([\d,]+)', brief)
    cap = min(left, float(allowance[1].replace(",",""))) if allowance else left
    price = 2*float(arm[1])+ (float(fee[1]) if fee else 0) if arm else None
    earliest = date.fromisoformat(r["as_of"])+timedelta(days=max(windows)+1) if windows else None
    goal = r["objective"]
    rule = (f"Randomize 50/50. Require {'lower' if goal=='cost_per_outcome' else 'higher'} "
            f"{goal} and {r['secondary_metric']} {r['secondary_operator']} "
            f"{r['secondary_limit_pct']}% after both arms settle. Keep control if inconclusive.")
    location = region[1] if region else d["region"]
    proposal = dict(status="proposed", comparison_id=None, arms=["Current version",edit],
        varied=[cue], held_fixed=[location,"audience","placement","offer","spend","destination"],
        decision_rule=rule, estimated_cost_usd=price, available_usd=cap,
        affordable=price<=cap if price is not None else None,
        earliest_readout=str(earliest) if earliest else None,
        timing_assumption="One delivery day plus longest observed secondary window. Additional reporting lag unknown.",
        within_deadline=earliest<=date.fromisoformat(r["decision_deadline"]) if earliest else None)
    recommendation = dict(ad_variant_id=d["ad_id"], element=cue,
        reference=d["ad_copy"] or d["cta"], proposed_change=edit,
        reason=f"Isolate the effect on {r['success_event']} in {location}.",source_id=d["ad_id"])
    return recommendation, proposal
