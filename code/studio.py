"""Build a private, offline dashboard from the scored run."""
import csv
import json
import re
from contextlib import closing
from main import DATA, ROOT, connect, run
from forecast import backtest
from media import catalog


def assemble(db, media):
    cases = []
    briefs = {}
    for f in (DATA/"campaign_briefs").glob("*.md"):
        body = f.read_text()
        briefs[re.search(r"campaign_\d+",body)[0]] = body
    with (DATA/"marketing_requests.csv").open() as src, (ROOT/"output.csv").open() as out:
        for r,row in zip(csv.DictReader(src),csv.DictReader(out),strict=True):
            assert r["case_id"]==row["case_id"]
            metrics = json.loads(row["decision_metrics_json"])
            for m in metrics:
                d = db.execute("""SELECT * FROM delivery_report JOIN case_scopes USING(scope_id)
                    JOIN ads USING(ad_id) WHERE delivery_id=? AND case_id=?""",
                    (m["delivery_id"],r["case_id"])).fetchone()
                m.update(region=d["region"],channel=d["channel"],copy=d["ad_copy"],cta=d["cta"],
                         media=media[d["media_path"].splitlines()[0]] if d["media_path"] else dict(kind="Text"),
                         slides=[media[path] for path in d["media_path"].splitlines()])
                segment = db.execute("""SELECT *, 1.0*playbacks_at_end/playbacks_at_start AS retention
                    FROM video_segment_metrics WHERE delivery_id=? AND reported_on<=?
                    AND playbacks_at_start>0 ORDER BY retention LIMIT 1""",
                    (m["delivery_id"],r["as_of"])).fetchone()
                if segment:
                    m["segment"] = dict(segment)
            brief = briefs[r["campaign_id"]]
            cases.append(dict(id=r["case_id"],brand=brief.splitlines()[0].strip("# ").split(" · ")[0],
                brief=brief, date=r["as_of"], deadline=r["decision_deadline"], question=r["question"],
                event=r["success_event"], goal=r["objective"], budget=float(r["budget_usd"]),
                left=float(row["unallocated_budget_usd"]), metrics=metrics, why=row["rationale"],
                plan=json.loads(row["allocations_json"]), tests=json.loads(row["comparisons_json"]),
                edits=json.loads(row["creative_recommendations_json"]), refs=json.loads(row["evidence_refs_json"])))
    return cases


def build():
    run()
    media = catalog(DATA)
    with closing(connect()) as db:
        cases = assemble(db, media)
    result = dict(cases=cases, score=backtest(cases), assets=len(media))
    target = ROOT/"studio.html"
    template = (ROOT/"code"/"studio.html").read_text()
    target.write_text(template.replace("__DATA__",json.dumps(result,allow_nan=False).replace("<",r"\u003c")))
    print(target, result["score"], result["assets"])
    return result


if __name__ == "__main__":
    build()
