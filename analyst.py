"""Campaign planner. Monetary inputs are whole USD."""
import argparse
import csv
import random
import sqlite3
from contextlib import closing

FIELDS = "campaign market ad spend revenue impressions clicks orders cap".split()


def demo():
    rng = random.Random(42)
    for i in range(1, 31):
        cap = rng.randrange(5, 21) * 100
        for market in ("Midwest", "South", "West"):
            for ad in ("Product", "Testimonial"):
                impressions = rng.randrange(1000, 30000)
                clicks = int(impressions * rng.uniform(.003, .045))
                orders = int(clicks * rng.uniform(.01, .09))
                yield (f"C{i:02}", market, ad, impressions // 50,
                       orders * 40, impressions, clicks, orders, cap)


def read_rows(file):
    reader = csv.DictReader(file)
    if reader.fieldnames != FIELDS:
        raise ValueError("Expected " + ",".join(FIELDS))
    for row in reader:
        if None in row or not all(v and v.strip() for v in row.values()):
            raise ValueError(f"Incomplete or extra fields on line {reader.line_num}")
        yield tuple(row[k].strip() for k in FIELDS[:3]) + tuple(
            int(row[k]) for k in FIELDS[3:])


def performance(rows):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE ads(
            campaign TEXT, market TEXT, ad TEXT,
            spend INTEGER CHECK(spend >= 0), revenue INTEGER CHECK(revenue >= 0),
            impressions INTEGER, clicks INTEGER, orders INTEGER,
            cap INTEGER CHECK(cap >= 0),
            CHECK(impressions >= clicks AND clicks >= orders AND orders >= 0),
            PRIMARY KEY(campaign, market, ad))""")
        db.executemany("INSERT INTO ads VALUES(?,?,?,?,?,?,?,?,?)", rows)
        if db.execute("""SELECT campaign FROM ads GROUP BY campaign
                         HAVING MIN(cap) <> MAX(cap)""").fetchone():
            raise ValueError("Use one cap per campaign")
        result = [dict(r) for r in db.execute("""
            SELECT *, 1.0*revenue/NULLIF(spend,0) AS roas,
                   100.0*clicks/NULLIF(impressions,0) AS ctr_pct,
                   1.0*spend/NULLIF(orders,0) AS cpa
            FROM ads ORDER BY roas DESC, orders DESC, campaign, market, ad""")]
    if not result:
        raise ValueError("No ads supplied")
    return result


def plan(rows, budget, target=2.0):
    if budget < 0 or not 0 < target < float("inf"):
        raise ValueError("Budget must be nonnegative and target positive")
    remaining = {}
    report = performance(rows)
    for r in report:
        room = remaining.setdefault(r["campaign"], r["cap"])
        amount = 0
        if not r["spend"] or r["orders"] < 10:
            reason = "Need positive spend and at least 10 orders"
        elif r["roas"] < target:
            reason = "Below target ROAS"
        elif not room:
            reason = "Campaign cap reached"
        elif not budget:
            reason = "Budget exhausted"
        else:
            amount = min(room, budget, r["spend"])
            reason = "Met target. Limited by " + ", ".join(
                name for name, limit in [("cap", room), ("budget", budget),
                                          ("prior spend", r["spend"])] if amount == limit)
        remaining[r["campaign"]] -= amount
        budget -= amount
        test = ("Collect impressions first" if not r["impressions"] else
                "Test a benefit-led headline against control. Measure CTR."
                if r["ctr_pct"] < 1 else
                "Test a clearer offer against control. Measure orders per click.")
        r.update(allocation=amount, reason=reason, creative_test=test)
    return report, budget


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input")
    parser.add_argument("--budget", type=int, default=25000)
    parser.add_argument("--target", type=float, default=2)
    parser.add_argument("--output", default="recommendations.csv")
    args = parser.parse_args()
    if args.input:
        with open(args.input, encoding="utf-8-sig", newline="") as source:
            report, left = plan(read_rows(source), args.budget, args.target)
    else:
        print("Synthetic demo")
        report, left = plan(demo(), args.budget, args.target)
    with open(args.output, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(report[0]))
        writer.writeheader()
        writer.writerows(report)
    print(f"Allocated ${args.budget-left:,} | Unallocated ${left:,}")
