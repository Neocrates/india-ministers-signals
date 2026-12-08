"""Selection or environment? Split the 2010s -> 2020s fall in unscripted speech scores into
(a) the same ministers scoring differently in the two decades, and (b) who entered and who left.
Scores are first adjusted for log length, turn type, language and house (not for decade).
  python3 build/same_minister.py            -> full/same_minister.txt
"""
import collections, glob, gzip, json, math, statistics as st, sys
import numpy as np
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
UN = {"reply", "supplementary", "exchange"}
S = {}
for s in ["ls_ia", "ls_sansad", "rs"]:
    for l in gzip.open(f"full/sample_{s}.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(l); S[r["id"]] = r
H = {r["id"]: r for f in glob.glob("full/score_out/*.json") for r in json.load(open(f, encoding="utf-8")) if isinstance(r, dict) and "id" in r}
rows = []
for i, r in H.items():
    v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
    if i in S and r.get("scorable") and r.get("turn_type") in UN and v:
        s = S[i]
        rows.append(dict(pid=s["person_id"], year=int(s["date"][:4]), dec=s["date"][:3] + "0s", w=s["words"], t=r["turn_type"], lang=r.get("language"),
                         house=s["house"], m=sum(v) / len(v), engages=r.get("engages_other_side"), blame=float(bool(r.get("blames_others")))))
out = []
def P(*a):
    line = " ".join(str(x) for x in a); print(line); out.append(line)
def adjust(key):
    rr = [r for r in rows if r[key] is not None]
    A = np.array([[1, math.log(r["w"]), r["t"] == "supplementary", r["t"] == "exchange", r["lang"] != "english", r["house"] == "rs"] for r in rr], float)
    y = np.array([r[key] for r in rr], float)
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    for r, e in zip(rr, y - A @ b + y.mean()): r["a_" + key] = e
for k in ("m", "engages", "blame"): adjust(k)
P(f"unscripted scored turns {len(rows)}, ministers {len({r['pid'] for r in rows})}")
def boot_mean(x, n=4000):
    rng = np.random.default_rng(1); x = np.array(x, float)
    return np.percentile([x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)], [2.5, 97.5])

def compare(d0, d1, f0, f1, label, MIN=3):
    P(f"\n=== {label}: {d0} against {d1}")
    g = collections.defaultdict(lambda: {0: [], 1: []})
    for r in rows:
        if f0(r): g[r["pid"]][0].append(r)
        elif f1(r): g[r["pid"]][1].append(r)
    for key, name in (("a_m", "overall score"), ("a_engages", "engages the other side"), ("a_blame", "blames others (share of turns)")):
        def mean(rs): return st.mean(r[key] for r in rs if key in r)
        all0 = [r for p in g for r in g[p][0] if key in r]; all1 = [r for p in g for r in g[p][1] if key in r]
        P(f"\n  {name}: all turns {d0} {mean(all0):.2f} (n {len(all0)})  {d1} {mean(all1):.2f} (n {len(all1)})  change {mean(all1) - mean(all0):+.2f}")
        both = [p for p in g if len(g[p][0]) >= MIN and len(g[p][1]) >= MIN]
        diffs = [mean(g[p][1]) - mean(g[p][0]) for p in both]
        if len(diffs) >= 5:
            lo, hi = boot_mean(diffs)
            P(f"    same ministers in both periods ({len(both)} with {MIN}+ turns in each): mean change {st.mean(diffs):+.2f}  95% interval {lo:+.2f} to {hi:+.2f}; {sum(d < 0 for d in diffs)} of {len(diffs)} fell")
        else:
            P(f"    same ministers in both periods: only {len(both)}, too few")
        anyboth = {p for p in g if g[p][0] and g[p][1]}
        stay0 = [r for p in anyboth for r in g[p][0] if key in r]; stay1 = [r for p in anyboth for r in g[p][1] if key in r]
        left = [r for p in g if p not in anyboth for r in g[p][0] if key in r]; new = [r for p in g if p not in anyboth for r in g[p][1] if key in r]
        if stay0 and stay1 and left and new:
            P(f"    {d0}: those who stayed {mean(stay0):.2f} (n {len(stay0)}), those who left {mean(left):.2f} (n {len(left)})")
            P(f"    {d1}: those who stayed {mean(stay1):.2f} (n {len(stay1)}), new entrants {mean(new):.2f} (n {len(new)})")
            P(f"    stayers' own change {mean(stay1) - mean(stay0):+.2f}; new entrants against the leavers they replaced {mean(new) - mean(left):+.2f}; new entrants against stayers in {d1} {mean(new) - mean(stay1):+.2f}")
compare("2010s", "2020s", lambda r: r["dec"] == "2010s", lambda r: r["dec"] == "2020s", "by decade")
compare("2014-2019", "2020-2026", lambda r: 2014 <= r["year"] <= 2019, lambda r: r["year"] >= 2020, "same government only")
compare("2000s", "2010s", lambda r: r["dec"] == "2000s", lambda r: r["dec"] == "2010s", "earlier pair, for comparison")

# all decades: decade effects with and without a fixed effect per minister
P("\n=== Decade effects on the adjusted overall score, relative to the 2010s")
decs = sorted({r["dec"] for r in rows}); base = "2010s"
def fit(fe):
    pids = sorted({r["pid"] for r in rows}) if fe else []
    ix = {p: i for i, p in enumerate(pids)}
    A = np.zeros((len(rows), len(decs) - 1 + (len(pids) if fe else 1)))
    dd = [d for d in decs if d != base]
    for i, r in enumerate(rows):
        if r["dec"] != base: A[i, dd.index(r["dec"])] = 1
        A[i, len(dd) + (ix[r["pid"]] if fe else 0)] = 1
    y = np.array([r["a_m"] for r in rows])
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    return dict(zip(dd, b[: len(dd)])), (dict(zip(pids, b[len(dd):])) if fe else None)
plain, _ = fit(False); within, fe = fit(True)
for d in decs:
    if d != base: P(f"  {d}: all turns {plain[d]:+.2f}   within the same ministers {within[d]:+.2f}")
first = {}
for r in rows: first[r["pid"]] = min(first.get(r["pid"], 9999), r["year"])
n = collections.Counter(r["pid"] for r in rows)
P("\n=== Ministers' own level (fixed effect, decade effects removed), by decade of first scored turn; ministers with 4+ turns")
g = collections.defaultdict(list)
for p, v in fe.items():
    if n[p] >= 4: g[str(first[p])[:3] + "0s"].append(v)
allv = [v for vs in g.values() for v in vs]
for d in sorted(g): P(f"  entered {d}: {len(g[d]):3d} ministers, mean level {st.mean(g[d]) - st.mean(allv):+.2f}")
P("\nCAUTION on the two tables above: with a fixed effect per minister, a steady trend over time cannot be told apart from a steady trend")
P("across entry cohorts or over a career (the two tables mirror each other). Read only the paired comparisons further up.")
open("full/same_minister.txt", "w").write("\n".join(out) + "\n")
