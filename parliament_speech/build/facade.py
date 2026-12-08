"""Facade test: does a minister's degree or career predict how they reason on the floor?
Speech score per minister = mean residual of unscripted turns after adjusting for decade, log length, type and language
(so ministers are compared with others speaking in the same era and format)."""
import csv, glob, gzip, json, math, collections, statistics as st, sys
import numpy as np
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
UN = {"reply", "supplementary", "exchange"}
srcs = sys.argv[1:] or ["ls_ia"]
S = {}
for s in srcs:
    for l in gzip.open(f"full/sample_{s}.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(l); S[r["id"]] = r
H = {r["id"]: r for f in glob.glob("full/score_out/*.json") for r in json.load(open(f, encoding="utf-8"))}
rows = []
for i, r in H.items():
    v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
    if i in S and r.get("scorable") and r.get("turn_type") in UN and v:
        s = S[i]; rows.append(dict(pid=s["person_id"], dec=s["date"][:3], w=s["words"], t=r["turn_type"], lang=r.get("language"), m=sum(v) / len(v),
                                   **{k: r.get(k) for k in SC}, house=s["house"]))
decs = sorted({r["dec"] for r in rows})
def X(r):
    return [1, math.log(r["w"]), r["t"] == "supplementary", r["t"] == "exchange", r["lang"] != "english", r["house"] == "rs"] + [r["dec"] == d for d in decs[1:]]
def resid(key):
    rr = [r for r in rows if r[key] is not None]
    A = np.array([X(r) for r in rr], float); y = np.array([r[key] for r in rr], float)
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    return rr, y - A @ b
P = {r["person_id"]: r for r in csv.DictReader(open("../cabinet_education/data/people_index.csv", encoding="utf-8"))}
def per_person(key):
    rr, e = resid(key); g = collections.defaultdict(list)
    for r, x in zip(rr, e): g[r["pid"]].append(x)
    return {p: (st.mean(v), len(v)) for p, v in g.items() if len(v) >= 4}
HOUSES = collections.defaultdict(collections.Counter)
for r in rows: HOUSES[r["pid"]][r["house"]] += 1
M = per_person("m")
print(f"unscripted turns {len(rows)}; ministers with 4+ turns {len(M)}; of them in the index {sum(p in P for p in M)}")
def corr(a, b):
    a, b = np.array(a, float), np.array(b, float); return float(np.corrcoef(a, b)[0, 1])
def boot(a, b, n=2000):
    rng = np.random.default_rng(1); a, b = np.array(a, float), np.array(b, float); cs = []
    for _ in range(n):
        i = rng.integers(0, len(a), len(a)); cs.append(np.corrcoef(a[i], b[i])[0, 1])
    return np.percentile(cs, [2.5, 97.5])
FAC = []
print("\nCorrelation of a minister's adjusted speech score with the Preparation Index parts (95% bootstrap interval)")
for key in ["m"] + SC:
    Mk = per_person(key) if key != "m" else M
    for f in ["A_degree", "Q_credibility", "T_career", "index"]:
        pairs = [(Mk[p][0], float(P[p][f])) for p in Mk if p in P and P[p][f] not in ("", None)]
        if f == "Q_credibility":
            pairs = [(x, y) for (x, y), p in zip(pairs, [p for p in Mk if p in P and P[p][f] not in ("", None)]) if P[p]["highest_level"] not in ("Below 10", "Class 10", "Class 12", "Some college", "")]
        if len(pairs) > 20 and (key == "m" or f in ("A_degree", "T_career")):
            lo, hi = boot(*zip(*pairs))
            print(f"  {key:20s} vs {f:14s} n {len(pairs):3d}  r {corr(*zip(*pairs)):+.2f}  [{lo:+.2f}, {hi:+.2f}]")
            FAC.append(["overall" if key == "m" else key, f, len(pairs), f"{corr(*zip(*pairs)):+.2f}", f"{lo:+.2f}", f"{hi:+.2f}"])
GRP = []
ORDER = {"career_level": ("Career outside politics", ["None", "Modest", "Substantial", "Distinguished"]),
         "highest_level": ("Highest degree", ["Secondary", "Higher secondary", "Undergraduate (incomplete)", "Graduate", "Postgraduate", "Doctorate"])}
print("\nAdjusted speech score by group (mean, n)")
for f in ["highest_level", "group", "career_level", "institution_tier"]:
    g = collections.defaultdict(list)
    for p in M:
        if p in P: g[P[p][f]].append(M[p][0])
    if f in ORDER:
        GRP += [[ORDER[f][0], k, len(g[k]), round(st.mean(g[k]), 3)] for k in ORDER[f][1] if g.get(k)]
    print(f"  {f}: " + "; ".join(f"{k} {st.mean(v):+.2f} (n={len(v)})" for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))))
with open("full/minister_scores.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["person_id", "name", "turns", "adjusted_score", "A_degree", "Q_credibility", "T_career", "index", "highest_level", "group", "lok_sabha_turns", "rajya_sabha_turns"])
    for p, (v, n) in sorted(M.items(), key=lambda kv: -kv[1][0]):
        q = P.get(p, {}); w.writerow([p, q.get("name", ""), n, round(v, 3), q.get("A_degree"), q.get("Q_credibility"), q.get("T_career"), q.get("index"), q.get("highest_level"), q.get("group"), HOUSES[p]["ls"], HOUSES[p]["rs"]])
for name, head, data in (("facade", ["speech_measure", "index_part", "ministers", "r", "ci_low", "ci_high"], FAC),
                         ("groups", ["measure", "group", "ministers", "mean_adjusted_score"], GRP)):
    with open(f"full/{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(head); w.writerows(data)
print("\nwrote full/minister_scores.csv, full/facade.csv, full/groups.csv")
