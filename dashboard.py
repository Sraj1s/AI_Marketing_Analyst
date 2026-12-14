"""Render the planner's CSV locally, without external scripts."""
import csv
from collections import Counter
from html import escape
from pathlib import Path
import sys

source = Path(sys.argv[1] if len(sys.argv) > 1 else "recommendations.csv")
with source.open(encoding="utf8", newline="") as file:
    rows = list(csv.DictReader(file))
markets = Counter()
for row in rows:
    markets[row["market"]] += int(row["allocation"])
total = sum(markets.values())
page = """<!doctype html><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Campaign planner</title>
<style>
body{font:16px system-ui;color:#162c36;background:#f4f7f6;margin:5%}
header,section{padding:24px;border-radius:16px;margin-bottom:20px;background:white;overflow:auto}
header{background:#103338;color:#b5f5da}h1{color:white;margin:8px 0}
table{width:100%;border-collapse:collapse;font-size:14px}
td,th{text-align:left;padding:12px;border-bottom:1px solid #dde6e4;min-width:70px}
td:nth-last-child(-n+2){min-width:210px}tr:hover{background:#effaf7}
progress{accent-color:#108779;width:45%;margin:0 16px}
input{font:inherit;padding:10px;border:1px solid #abc;border-radius:8px}
</style><header>MEDIA PLAN &nbsp; / &nbsp; USD"""
page += f"<h1>${total:,} allocated</h1>{len(set(r['campaign'] for r in rows))} campaigns reviewed · {escape(source.name)}</header>"
page += "<section><h2>Spend by market</h2>"
for market, value in markets.most_common():
    page += f'<p>{escape(market)}<progress max="{total or 1}" value="{value}"></progress>${value:,} · {value/(total or 1):.1%}</p>'
page += """</section><section><h2>Ad decisions</h2>
<input type="search" placeholder="Search decisions" aria-label="Search decisions">
<table><thead><tr><th>Campaign<th>Market<th>Ad<th>Plan<th>ROAS<th>CTR<th>Reason<th>Suggested test</thead><tbody>"""
for r in rows:
    roas = f"{float(r['roas']):.2f}×" if r["roas"] else "—"
    ctr = f"{float(r['ctr_pct']):.2f}%" if r["ctr_pct"] else "—"
    cells = [r["campaign"], r["market"], r["ad"], "$"+r["allocation"],
             roas, ctr, r["reason"], r["creative_test"]]
    page += "<tr>" + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>"
page += """</tbody></table></section><script>
document.querySelector('input').oninput = function(){
 for(const row of document.querySelectorAll('tbody tr'))
   row.hidden = !row.textContent.toLowerCase().includes(this.value.toLowerCase());
};
</script>"""
Path("dashboard.html").write_text(page, encoding="utf8")
