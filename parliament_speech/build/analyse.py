"""Join scores with the sample and report by decade, by type, within length bands, by language."""
import collections, glob, gzip, json, statistics as st, sys
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
src = sys.argv[1] if len(sys.argv) > 1 else "ls_ia"          # several sources of one house: ls_ia+ls_sansad
S = {json.loads(l)["id"]: json.loads(l) for s in src.split("+") for l in gzip.open(f"full/sample_{s}.jsonl.gz", "rt", encoding="utf-8")}
H = {}
for f in sorted(f for s in src.split("+") for f in glob.glob(f"full/score_out/{s}_*.json")):
    try:
        for r in json.load(open(f, encoding="utf-8")):
            if r.get("id") in S: H[r["id"]] = r
    except Exception as e:
        print("bad file", f, e)
def mean(r):
    v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
    return sum(v) / len(v) if v else None
rows = []
for i, r in H.items():
    m = mean(r)
    if r.get("scorable") and m is not None:
        s = S[i]; rows.append({"id": i, "dec": s["date"][:3] + "0s", "year": int(s["date"][:4]), "type": r.get("turn_type"), "lang": r.get("language"),
                               "words": s["words"], "m": m, "pid": s["person_id"], **{k: r.get(k) for k in SC},
                               "attack": r.get("personal_attack"), "blame": r.get("blames_others"), "interrupt": r.get("heavily_interrupted")})
print(f"scored files cover {len(H)} of {len(S)} drawn turns; scorable {len(rows)}")
print("type counts", dict(collections.Counter(r['type'] for r in rows)))
def table(title, key, flt=lambda r: True):
    g = collections.defaultdict(list)
    for r in rows:
        if flt(r): g[key(r)].append(r)
    print(f"\n{title}")
    for k in sorted(g):
        v = g[k]; ms = [r["m"] for r in v]
        low = sum(m < 1.0 for m in ms) / len(ms)
        print(f"  {str(k):10s} n {len(v):4d} mean {st.mean(ms):.2f}  low(<1) {low:4.0%}  " +
              " ".join(f"{s[:7]} {st.mean([r[s] for r in v if r[s] is not None]):.2f}" for s in SC if any(r[s] is not None for r in v)) +
              f"  attack {sum(bool(r['attack']) for r in v)/len(v):.0%} blame {sum(bool(r['blame']) for r in v)/len(v):.0%} interrupted {sum(bool(r['interrupt']) for r in v)/len(v):.0%}")
UN = {"reply", "supplementary", "exchange"}
table("ALL SCORABLE, by decade", lambda r: r["dec"])
table("UNSCRIPTED ONLY (reply, supplementary, exchange), by decade", lambda r: r["dec"], lambda r: r["type"] in UN)
for t in ["reply", "supplementary", "exchange", "prepared"]:
    table(f"type = {t}, by decade", lambda r: r["dec"], lambda r, t=t: r["type"] == t)
for lo, hi in [(150, 300), (300, 700), (700, 10**6)]:
    table(f"unscripted, {lo}-{hi} words, by decade", lambda r: r["dec"], lambda r, lo=lo, hi=hi: r["type"] in UN and lo <= r["words"] < hi)
table("unscripted, by language", lambda r: r["lang"], lambda r: r["type"] in UN)
table("unscripted English only, by decade", lambda r: r["dec"], lambda r: r["type"] in UN and r["lang"] == "english")
# simple least squares: mean ~ year + log(words) + type dummies, unscripted
import math
xs = [r for r in rows if r["type"] in UN]
if len(xs) > 50:
    try:
        import numpy as np
        X = np.array([[1, (r["year"] - 1985) / 10, math.log(r["words"]), r["type"] == "supplementary", r["type"] == "exchange", r["lang"] != "english"] for r in xs], float)
        y = np.array([r["m"] for r in xs])
        b, *_ = np.linalg.lstsq(X, y, rcond=None)
        has_lang = X[:, 5].any()          # Rajya Sabha to 1987 is all English: the column is then empty
        if not has_lang:
            X = X[:, :5]; b, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ b; s2 = res @ res / (len(y) - X.shape[1]); se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
        print("\nOLS on unscripted turns: per-decade slope %.3f (se %.3f); log-length %.3f" % (b[1], se[1], b[2]) +
              ("; non-English %.3f (se %.3f)" % (b[5], se[5]) if has_lang else "; no non-English turns"))
    except ImportError:
        print("numpy not available")
