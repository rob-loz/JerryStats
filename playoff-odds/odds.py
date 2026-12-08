"""Dock Round the Clock playoff odds.

Usage:  python3 odds.py [path/to/index.html]
- Add each finished week's scores to WEEKS below (and remove it from FUTURE).
- Running it re-simulates every week, prints a summary, writes the three JSON
  data files, and (if index.html is given) updates the page in place.
Needs: numpy.
"""
import json, re, sys
from math import erf, sqrt
import numpy as np

# roster_id -> (team name, owner)
TEAMS = {1: ("Trey's Team of Tegrity", "Morbs"), 2: ("Shacksonville Shaguars", "Joel"), 3: ("Tusken Raiders", "Rob"),
         4: ("Ya Ball Zach Ertz", "Jarrad"), 5: ("Fitzycent199", "Cam"), 6: ("MurderMurderGATTACA", "Jum"),
         7: ("Purf Silly Turtles", "Kenneth"), 8: ("Bogan Bucs", "Adam"), 9: ("deanoss4", "Dean"), 10: ("Seconded Slingers", "Dan")}

# Finished weeks: week -> [(roster_id, matchup_id, points), ...] from /matchups/<week>
WEEKS = {
 1: [(1,4,118.23),(2,1,78.33),(3,3,139.73),(4,5,130.5),(5,3,85.32),(6,5,134.65),(7,1,149.89),(8,4,142.99),(9,2,137.43),(10,2,98.99)],
 2: [(1,5,138.03),(2,1,106.38),(3,2,90.12),(4,4,107.71),(5,4,70.55),(6,5,142.89),(7,2,95.83),(8,3,113.39),(9,3,143.83),(10,1,75.07)],
 3: [(1,5,88.97),(2,1,105.38),(3,1,111.2),(4,3,81.45),(5,5,88.59),(6,4,152.75),(7,3,166.79),(8,2,117.49),(9,4,122.57),(10,2,145.54)],
 4: [(1,4,114.23),(2,1,125.22),(3,2,105.45),(4,2,123.35),(5,5,151.43),(6,3,89.39),(7,4,145.74),(8,1,119.75),(9,5,96.15),(10,3,134.79)],
 5: [(1,3,100.51),(2,1,110.95),(3,3,96.29),(4,1,117.44),(5,4,169.03),(6,2,126.67),(7,5,125.97),(8,2,140.27),(9,5,72.83),(10,4,186.33)],
 6: [(1,2,90.15),(2,1,100.64),(3,4,83.91),(4,2,89.73),(5,3,101.43),(6,1,76.05),(7,5,185.26),(8,3,77.4),(9,4,106.88),(10,5,81.53)],
 7: [(1,5,114.18),(2,1,118.15),(3,2,99.5),(4,4,115.32),(5,4,138.14),(6,5,108.39),(7,2,140.79),(8,3,96.43),(9,3,93.63),(10,1,92.75)],
 8: [(1,2,117.63),(2,1,174.95),(3,5,62.95),(4,4,86.03),(5,1,113.33),(6,3,120.65),(7,3,159.77),(8,5,88.96),(9,2,128.31),(10,4,105.88)],
 9: [(1,3,130.6),(2,1,135.17),(3,4,100.72),(4,5,68.38),(5,2,121.4),(6,4,98.44),(7,2,128.83),(8,5,95.39),(9,1,127.41),(10,3,146.39)],
 10: [(1,4,131.58),(2,1,139.96),(3,3,129.06),(4,5,135.21),(5,3,104.75),(6,5,127.14),(7,1,159.89),(8,4,80.77),(9,2,126.55),(10,2,99.7)],
 11: [(1,1,120.27),(2,1,109.47),(3,5,64.51),(4,3,107.64),(5,2,130.17),(6,2,141.39),(7,4,128.03),(8,4,88.13),(9,3,128.33),(10,5,72.03)],
 12: [(1,5,142.11),(2,1,99.34),(3,1,108.77),(4,3,108.92),(5,5,110.5),(6,4,148.58),(7,3,142.65),(8,2,105.54),(9,4,141.56),(10,2,163.03)],
 13: [(1,4,116.79),(2,1,101.77),(3,2,91.76),(4,2,84.93),(5,5,88.17),(6,3,110.69),(7,4,79.35),(8,1,130.15),(9,5,107.87),(10,3,97.7)],
}
# Remaining regular-season fixtures (roster_id pairs). Delete a week here once it's in WEEKS.
FUTURE = {
          14: [(2,4),(6,8),(1,3),(5,10),(7,9)], 15: [(1,4),(2,6),(5,8),(3,9),(7,10)]}

LAST_REG_WEEK = 15      # playoffs start week 16, top 4 qualify
K = 10.0                # shrinkage: own average weighs n/(n+K) after n games
SD = 25.0               # weekly score spread
N = 50000               # simulated seasons per snapshot
T = list(range(1, 11))

def pairs(w):
    if w in FUTURE: return FUTURE[w]
    ms = {}
    for r, m, p in WEEKS[w]: ms.setdefault(m, []).append(r)
    return [tuple(v) for v in ms.values()]

LAST = max(WEEKS)
SCH = {w: pairs(w) for w in range(1, LAST_REG_WEEK + 1)}
for w in SCH: assert sorted(x for p in SCH[w] for x in p) == T, f"week {w} schedule incomplete"
PTS = {(w, r): p for w in WEEKS for r, m, p in WEEKS[w]}

def state(k):
    wins = {t: 0 for t in T}; pf = {t: 0.0 for t in T}; pa = {t: 0.0 for t in T}
    for w in range(1, k + 1):
        for a, b in SCH[w]:
            sa, sb = PTS[(w, a)], PTS[(w, b)]
            pf[a] += sa; pf[b] += sb; pa[a] += sb; pa[b] += sa
            wins[a if sa > sb else b] += 1
    lg = np.mean([pf[t] / k for t in T])
    rat = {t: lg + (pf[t] / k - lg) * k / (k + K) for t in T}
    return wins, pf, pa, rat

def sim(k, seed, raw=False):
    wins, pf, pa, rat = state(k)
    rng = np.random.default_rng(seed)
    Wn = np.tile(np.array([wins[t] for t in T], float), (N, 1))
    PFn = np.tile(np.array([pf[t] for t in T]), (N, 1))
    mu = np.array([rat[t] for t in T])
    gres = {}                                       # (week, a, b) -> True in seasons where a beat b
    for w in range(k + 1, LAST_REG_WEEK + 1):
        sc = rng.normal(mu, SD, (N, 10)); PFn += sc
        for a, b in SCH[w]:
            Wn[:, a-1] += sc[:, a-1] > sc[:, b-1]; Wn[:, b-1] += sc[:, b-1] > sc[:, a-1]
            if raw: gres[(w, a, b)] = sc[:, a-1] > sc[:, b-1]
    rank = (-(Wn * 10000 + PFn)).argsort(1).argsort(1) + 1   # wins, then points for
    out = {}
    for t in T:
        r = rank[:, t-1]
        out[t] = dict(top4=float((r <= 4).mean()), bottom4=float((r >= 7).mean()), first=float((r == 1).mean()),
                      last=float((r == 10).mean()), exp_wins=float(Wn[:, t-1].mean()), dist=[float((r == j).mean()) for j in range(1, 11)])
    return (wins, pf, pa, rat, out, rank, gres) if raw else (wins, pf, pa, rat, out)

def clinch_status(k):
    """Exact status from every win/loss combination of the remaining games (no simulation).
    'clinched' / 'safe' hold even if every points-for tiebreak goes against the team;
    'eliminated' / 'locked' hold even if every tiebreak goes its way."""
    games = [(a, b) for w in range(k + 1, LAST_REG_WEEK + 1) for a, b in SCH[w]]
    n = len(games)
    if n == 0 or n > 20: return {t: ('alive', 'alive') for t in T}
    wins = state(k)[0]
    C = 1 << n
    bits = (np.arange(C)[:, None] >> np.arange(n)) & 1          # 1 = first team in the pair wins
    W = np.tile(np.array([wins[t] for t in T]), (C, 1))
    for i, (a, b) in enumerate(games):
        W[:, a-1] += bits[:, i]; W[:, b-1] += 1 - bits[:, i]
    res = {}
    for t in T:
        ge = (W >= W[:, [t-1]]).sum(1) - 1                       # other teams with at least as many wins
        gt = (W > W[:, [t-1]]).sum(1)                            # other teams with more wins
        top = 'clinched' if (ge <= 3).all() else 'eliminated' if (gt >= 4).all() else 'alive'
        bot = 'safe' if (ge <= 5).all() else 'locked' if (gt >= 6).all() else 'alive'
        res[t] = (top, bot)
    return res

def path_rows(k, rank, gres):
    """Per team: top 4 / bottom 4 chance by number of remaining wins, the single most important game, exact status."""
    R = LAST_REG_WEEK - k
    status = clinch_status(k)
    rows = []
    for t in T:
        r = rank[:, t-1]
        arrs = {'top4': r <= 4, 'bottom4': r >= 7}
        games = []
        for w in range(k + 1, LAST_REG_WEEK + 1):
            for a, b in SCH[w]:
                if t == a: games.append((w, b, gres[(w, a, b)]))
                elif t == b: games.append((w, a, ~gres[(w, a, b)]))
        nwin = sum(g[2].astype(int) for g in games)
        by = []
        for j in range(R + 1):
            m = nwin == j
            ok = int(m.sum()) >= 100                             # too few seasons to quote a chance otherwise
            by.append(dict(wins=j, prob=round(float(m.mean()), 4),
                           top4=round(float(arrs['top4'][m].mean()), 4) if ok else None,
                           bottom4=round(float(arrs['bottom4'][m].mean()), 4) if ok else None))
        key = {}
        for name, arr in arrs.items():
            best = None
            for w, o, win in games:
                if win.sum() < 100 or (~win).sum() < 100: continue
                pw, pl = float(arr[win].mean()), float(arr[~win].mean())
                if best is None or abs(pw - pl) > abs(best['if_win'] - best['if_loss']):
                    best = dict(week=w, opponent=TEAMS[o][0], if_win=round(pw, 4), if_loss=round(pl, 4))
            key[name] = best
        rows.append(dict(team=TEAMS[t][0], games_left=R, top4_status=status[t][0], bottom4_status=status[t][1],
                         by_wins=by, key_game=key))
    return rows

hist, snaps = [], {}
for k in range(1, LAST + 1):
    wins, pf, pa, rat, out = sim(k, 100 + k); snaps[k] = (wins, pf, pa, rat, out)
    for t in T:
        hist.append(dict(week=k, team=TEAMS[t][0], wins=wins[t], losses=k - wins[t], rating=round(rat[t], 1),
                         top4=round(out[t]['top4'], 4), bottom4=round(out[t]['bottom4'], 4),
                         first=round(out[t]['first'], 4), last=round(out[t]['last'], 4)))

k = LAST; wins, pf, pa, rat, out = snaps[k]; prev = snaps[k - 1][4]
rem = range(k + 1, LAST_REG_WEEK + 1)
opp = {t: [] for t in T}
for w in rem:
    for a, b in SCH[w]: opp[a].append(b); opp[b].append(a)
remsos = {t: np.mean([rat[o] for o in opp[t]]) if opp[t] else 0 for t in T}
remrank = {t: i + 1 for i, t in enumerate(sorted(T, key=lambda t: -remsos[t]))}
parank = {t: i + 1 for i, t in enumerate(sorted(T, key=lambda t: -pa[t]))}
rows = []
for t in sorted(T, key=lambda t: (-wins[t], -pf[t])):
    r = dict(team=TEAMS[t][0], owner=TEAMS[t][1], record=f"{wins[t]}-{k - wins[t]}", wins=wins[t], losses=k - wins[t],
             pf=round(pf[t], 2), pa=round(pa[t], 2), ppg=round(pf[t] / k, 1), pa_per_game=round(pa[t] / k, 1), rating=round(rat[t], 1),
             played_sos_rank=parank[t], remaining_sos=round(remsos[t], 1), remaining_sos_rank=remrank[t],
             top4=round(out[t]['top4'], 4), bottom4=round(out[t]['bottom4'], 4), first=round(out[t]['first'], 4), last=round(out[t]['last'], 4),
             exp_wins=round(out[t]['exp_wins'], 2), top4_change=round(out[t]['top4'] - prev[t]['top4'], 4),
             bottom4_change=round(out[t]['bottom4'] - prev[t]['bottom4'], 4))
    for j in range(10): r[f"p{j + 1}"] = round(out[t]['dist'][j], 4)
    rows.append(r)
fx = []
for w in rem:
    for a, b in SCH[w]:
        p = 0.5 * (1 + erf((rat[a] - rat[b]) / (SD * sqrt(2))))
        fx.append(dict(week=w, team=TEAMS[a][0], opponent=TEAMS[b][0], win_prob=round(p, 3)))
        fx.append(dict(week=w, team=TEAMS[b][0], opponent=TEAMS[a][0], win_prob=round(1 - p, 3)))

# Path to the playoffs: re-run the same seeded simulation as the page's headline numbers, keeping the raw results
playoff_path = []
if rem:
    _, _, _, _, chk, rank_k, gres_k = sim(k, 100 + k, raw=True)
    assert all(abs(chk[t]['top4'] - out[t]['top4']) < 1e-12 for t in T), "path simulation drifted from the headline odds"
    playoff_path = path_rows(k, rank_k, gres_k)

json.dump(rows, open('league_odds.json', 'w'), indent=1)
json.dump(fx, open('fixtures.json', 'w'), indent=1)
json.dump(hist, open('odds_history.json', 'w'), indent=1)

print(f"After week {k}:")
for r in rows:
    print(f"  {r['team'][:22]:22} {r['record']:>5}  top4 {r['top4']*100:5.1f}% ({r['top4_change']*100:+5.1f})  bottom4 {r['bottom4']*100:5.1f}%  rem SoS #{r['remaining_sos_rank']}")

# Update the standalone page in place
if len(sys.argv) > 1 and rem:
    path = sys.argv[1]; h = open(path, encoding='utf-8').read()
    data = "window.__DATA={odds:" + json.dumps(rows) + ",fixtures:" + json.dumps(fx) + ",history:" + json.dumps(hist) + ",path:" + json.dumps(playoff_path) + "};"
    h, n = re.subn(r"window\.__DATA=\{.*?\};\n", lambda m: data + "\n", h, count=1, flags=re.S); assert n == 1
    first = rem[0]
    subs = [(r"After week \d+ of 15", f"After week {k} of 15"),
            (r"your week \d+–15 opponents", f"your week {first}–15 opponents"),
            (r"<thead><tr><th>Team</th>(<th>Week \d+</th>)+</tr></thead>",
             "<thead><tr><th>Team</th>" + "".join(f"<th>Week {w}</th>" for w in rem) + "</tr></thead>"),
            (r"for \(let w = \d+; w <= 15; w\+\+\)", f"for (let w = {first}; w <= 15; w++)"),
            (r"after every week from 1 to \d+", f"after every week from 1 to {k}"),
            (r"Snapshot after week \d+,", f"Snapshot after week {k},")]
    for pat, rep in subs:
        h, n = re.subn(pat, rep, h); assert n == 1, pat
    open(path, 'w', encoding='utf-8').write(h)
    print(f"Updated {path}")
