#!/usr/bin/env python3
"""Career regular-season totals for Stat Darts -> live/careers.json.

Reads "Player Totals.csv" from a checkout of sumitrodatta/bball-reference-datasets
(Basketball-Reference season tables, NBA + BAA; ABA excluded). For players traded
mid-season only the combined 2TM/3TM row is counted. Row format matches the app:
[name, first season, last season, main team, G, PTS, TRB, AST, STL, BLK, 3PM, FGM, FTM]
Usage: python sd_careers.py <path to Player Totals.csv> [out dir]
"""
import csv, json, os, re, sys, subprocess, datetime, collections

src, out_dir = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else ".")
F = ["g", "pts", "trb", "ast", "stl", "blk", "x3p", "fg", "ft"]
TOT = re.compile(r"^(\dTM|TOT)$")
seasons = collections.defaultdict(list)
for x in csv.DictReader(open(src, newline="", encoding="utf-8")):
    if x["lg"] in ("NBA", "BAA"): seasons[(x["player_id"], x["season"])].append(x)
car = {}
for (pid, s), rows in seasons.items():
    tot = [x for x in rows if TOT.match(x["team"])]
    use = tot[:1] if tot else rows
    c = car.setdefault(pid, {"n": rows[0]["player"], "y0": int(s), "y1": int(s), "tm": collections.Counter(), **{k: 0 for k in F}})
    c["y0"], c["y1"] = min(c["y0"], int(s)), max(c["y1"], int(s))
    for x in use:
        for k in F:
            v = x.get(k, "")
            c[k] += int(float(v)) if v not in ("", "NA") else 0
    for x in rows:
        if not TOT.match(x["team"]): c["tm"][x["team"]] += int(float(x["g"] or 0))
rows = sorted(([c["n"], c["y0"], c["y1"], c["tm"].most_common(1)[0][0] if c["tm"] else ""] + [c[k] for k in F] for c in car.values()), key=lambda r: -r[5])
try:
    asof = subprocess.check_output(["git", "-C", os.path.dirname(os.path.abspath(src)), "log", "-1", "--format=%cs"], text=True).strip()
except Exception:
    asof = datetime.date.today().isoformat()
os.makedirs(os.path.join(out_dir, "live"), exist_ok=True)
with open(os.path.join(out_dir, "live", "careers.json"), "w", encoding="utf-8") as f:
    json.dump({"asof": asof, "src": "Basketball-Reference season totals (sumitrodatta/bball-reference-datasets)", "rows": rows}, f, ensure_ascii=False, separators=(",", ":"))
print(f"wrote live/careers.json: {len(rows)} careers, as of {asof}")
