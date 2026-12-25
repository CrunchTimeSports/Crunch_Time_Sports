#!/usr/bin/env python3
"""Daily real-roster snapshot for Crunch Time's GM mode.

Writes live/rosters.json (in the current directory) with every team's ESPN roster
(salary, contract years, option type, injuries, age, position), this season's and
last season's per-game stats, and standings for the current season plus the ten
before it. The app reads this file from the repo's live-data branch and falls back
to calling ESPN from the browser when it is missing or more than 40 hours old.
Standard library only.
"""
import json, os, sys, time, datetime, urllib.request

SEASON = int(os.environ.get("GM_SEASON", "0")) or None
ESPN_ID = {"ATL":1,"BOS":2,"BKN":17,"CHA":30,"CHI":4,"CLE":5,"DAL":6,"DEN":7,"DET":8,"GSW":9,"HOU":10,"IND":11,"LAC":12,"LAL":13,"MEM":29,"MIA":14,"MIL":15,"MIN":16,"NOP":3,"NYK":18,"OKC":25,"ORL":19,"PHI":20,"PHX":21,"POR":22,"SAC":23,"SAS":24,"TOR":28,"UTA":26,"WAS":27}
ID2AB = {v: k for k, v in ESPN_ID.items()}
UA = {"User-Agent": "Mozilla/5.0 (CrunchTime GM roster bot)"}

def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return json.load(r)
        except Exception as e:
            err = e; time.sleep(2 + 3 * i)
    raise err

def season_now():
    if SEASON: return SEASON
    d = datetime.date.today()
    return d.year + 1 if d.month >= 8 else d.year   # the season ending year (2026-27 -> 2027)

def pos_of(p):
    p = (p or "F").upper()
    if p in ("C", "C-F"): return "C"
    if p in ("PG", "SG", "G", "G-F"): return "G"
    return "F"

def norm_ath(a):
    c = a.get("contract") or {}
    sal = round(c["salary"] / 1e6, 3) if c.get("salary") else None
    inj = a.get("injuries") or []
    return {"id": str(a.get("id")), "n": a.get("displayName") or a.get("fullName"),
            "pos": pos_of((a.get("position") or {}).get("abbreviation")), "age": a.get("age"),
            "sal": sal, "yrs": c.get("yearsRemaining"), "opt": c.get("optionType") or 0,
            "inj": "out" if any("out" in (i.get("status") or "").lower() for i in inj) else ("dtd" if inj else None),
            "exp": (a.get("experience") or {}).get("years"), "tw": sal is not None and sal < 1.0}

def roster(ab):
    j = get(f"https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/{ESPN_ID[ab]}/roster")
    out = []
    for e in j.get("athletes", []):
        if isinstance(e.get("items"), list): out += e["items"]
        elif e.get("fullName") or e.get("displayName"): out.append(e)
    if not out: raise RuntimeError("empty roster " + ab)
    return [norm_ath(a) for a in out]

def parse_stats(j):
    defs = {c["name"]: c.get("names", []) for c in j.get("categories", [])}
    rows = []
    for a in j.get("athletes", []):
        v = {}
        for c in a.get("categories", []):
            for nm, x in zip(defs.get(c["name"], []), c.get("values", [])):
                v.setdefault(nm, x)
        at = a.get("athlete") or {}
        if not v.get("gamesPlayed"): continue
        pct = lambda k: v[k] / 100 if v.get(k) is not None else None
        rows.append({"n": at.get("displayName") or at.get("fullName"), "id": str(at.get("id")) if at.get("id") else None, "age": at.get("age"),
                     "g": v.get("gamesPlayed"), "min": v.get("avgMinutes"), "pts": v.get("avgPoints"), "reb": v.get("avgRebounds"),
                     "ast": v.get("avgAssists"), "stl": v.get("avgSteals"), "blk": v.get("avgBlocks"), "tov": v.get("avgTurnovers"),
                     "fga": v.get("avgFieldGoalsAttempted"), "fta": v.get("avgFreeThrowsAttempted"), "fg": pct("fieldGoalPct"), "ft": pct("freeThrowPct")})
    return rows

def stats(y):
    base = f"https://site.web.api.espn.com/apis/common/v3/sports/basketball/nba/statistics/byathlete?season={y}&seasontype=2&limit=100"
    first = get(base + "&page=1"); pages = min(8, (first.get("pagination") or {}).get("pages") or 1)
    rows = parse_stats(first)
    for p in range(2, pages + 1): rows += parse_stats(get(base + f"&page={p}"))
    return rows

def standings(y):
    j = get(f"https://site.api.espn.com/apis/v2/sports/basketball/nba/standings?season={y}")
    out = {}
    for cf in j.get("children", []):
        for e in (cf.get("standings") or {}).get("entries", []):
            ab = ID2AB.get(int((e.get("team") or {}).get("id") or 0))
            if not ab: continue
            s = {x["name"]: x.get("value") for x in e.get("stats", []) if x.get("name")}
            out[ab] = {"w": int(s.get("wins") or 0), "l": int(s.get("losses") or 0), "seed": int(s.get("playoffSeed") or 0)}
    return out

def main():
    y = season_now()
    teams = {ab: roster(ab) for ab in ESPN_ID}          # any failure aborts: never publish a partial league
    out = {"generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "season": y, "teams": teams, "stats": {}, "standings": {}}
    for k, yy in (("cur", y), ("prev", y - 1)):
        try: out["stats"][k] = stats(yy)
        except Exception as e: print("stats", yy, e, file=sys.stderr); out["stats"][k] = []
    for yy in range(y - 10, y + 1):
        try:
            s = standings(yy)
            if len(s) >= 30: out["standings"][str(yy)] = s
        except Exception as e: print("standings", yy, e, file=sys.stderr)
    os.makedirs("live", exist_ok=True)
    with open("live/rosters.json", "w") as f: json.dump(out, f, separators=(",", ":"))
    n = sum(len(v) for v in teams.values())
    print(f"wrote live/rosters.json: {n} players, {len(out['stats']['cur'])} stat lines, {len(out['standings'])} standings seasons")

if __name__ == "__main__":
    main()
