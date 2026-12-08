"""Write the dashboard's CSVs to full/dashboard/ from the scores. Run build/facade.py ls_ia ls_sansad rs first.
The three scorer checks (sonnet, paraphrase, decade guess) come from build/checks.py and are Lok Sabha only."""
import collections, csv, glob, gzip, json, shutil, statistics as st
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
UN = {"reply", "supplementary", "exchange"}
D = "full/dashboard"


def rows(srcs):
    S = {json.loads(l)["id"]: json.loads(l) for src in srcs if glob.glob(f"full/sample_{src}.jsonl.gz")
         for l in gzip.open(f"full/sample_{src}.jsonl.gz", "rt", encoding="utf-8")}
    H = {r["id"]: r for src in srcs for f in glob.glob(f"full/score_out/{src}_*.json")
         for r in json.load(open(f, encoding="utf-8")) if r.get("id") in S}
    out = []
    for i, r in H.items():
        v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
        if r.get("scorable") and v:
            out.append({**r, "dec": S[i]["date"][:3] + "0s", "m": sum(v) / len(v)})
    return out


def pct(xs, k):
    return round(100 * sum(bool(x.get(k)) for x in xs) / len(xs))


for srcs, tag in ((["ls_ia", "ls_sansad"], ""), (["rs"], "_rs")):
    R = rows(srcs)
    by = collections.defaultdict(list)
    for r in R:
        if r.get("turn_type") in UN:
            by[r["dec"]].append(r)
    with open(f"{D}/decades{tag}.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["decade", "turns", "mean"] + SC + ["blames_pct", "interrupted_pct", "attack_pct", "low_pct"])
        for d, xs in sorted(by.items()):
            w.writerow([d, len(xs), round(st.mean(x["m"] for x in xs), 2)] +
                       [round(st.mean(x[k] for x in xs if isinstance(x.get(k), (int, float))), 2) for k in SC] +
                       [pct(xs, "blames_others"), pct(xs, "heavily_interrupted"), pct(xs, "personal_attack"),
                        round(100 * sum(x["m"] < 1 for x in xs) / len(xs))])
    bt = collections.defaultdict(list)
    for r in R:
        if r.get("turn_type") in UN | {"prepared"}:
            bt[(r["dec"], r["turn_type"])].append(r["m"])
    with open(f"{D}/by_type{tag}.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["decade", "turn_type", "turns", "mean"])
        for d in sorted({k[0] for k in bt}):
            for t in ("reply", "supplementary", "exchange", "prepared"):
                if bt.get((d, t)):
                    w.writerow([d, t, len(bt[(d, t)]), round(st.mean(bt[(d, t)]), 2)])
# Sonnet re-score check: same turns, Haiku's score beside Sonnet's, by decade
S = {json.loads(l)["id"]: json.loads(l) for p in glob.glob("full/sample_*.jsonl.gz") for l in gzip.open(p, "rt", encoding="utf-8")}
H = {r["id"]: r for f in glob.glob("full/score_out/*.json") for r in json.load(open(f, encoding="utf-8"))}
SON = {r["id"]: r for f in glob.glob("full/check/sonnet_out/*.json") for r in json.load(open(f, encoding="utf-8"))}


def mean6(r):
    v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
    return sum(v) / len(v) if v else None


g = collections.defaultdict(list)
for i, r in SON.items():
    if r.get("scorable") and mean6(r) is not None and mean6(H[i]) is not None:
        g[S[i]["date"][:3] + "0s"].append((H[i], r))
with open(f"{D}/sonnet_check.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["decade", "turns", "haiku_mean", "sonnet_mean"] + [f"sonnet_{k}" for k in SC])
    for d, xs in sorted(g.items()):
        w.writerow([d, len(xs), round(st.mean(mean6(h) for h, _ in xs), 2), round(st.mean(mean6(s) for _, s in xs), 2)] +
                   [round(st.mean(s[k] for _, s in xs if isinstance(s.get(k), int)), 2) for k in SC])
# plain-paraphrase check: Haiku's score of the original against Haiku's score of the plain rewrite, same turns
PS = {r["id"]: r for f in glob.glob("full/check/para_score_out/*.json") for r in json.load(open(f, encoding="utf-8"))}
g = collections.defaultdict(list)
for i, r in PS.items():
    if r.get("scorable") and mean6(r) is not None and mean6(H[i]) is not None:
        g[S[i]["date"][:3] + "0s"].append((mean6(H[i]), mean6(r)))
with open(f"{D}/paraphrase_check.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["decade", "turns", "original_mean", "paraphrase_mean", "change"])
    for d, xs in sorted(g.items()):
        w.writerow([d, len(xs), round(st.mean(a for a, _ in xs), 2), round(st.mean(b for _, b in xs), 2), round(st.mean(b - a for a, b in xs), 2)])
# decade guess: share guessed exactly and within one decade
GU = {r["id"]: r for f in glob.glob("full/check/guess_out/*.json") for r in json.load(open(f, encoding="utf-8"))}
g = collections.defaultdict(list)
for i, r in GU.items():
    t, gs = int(S[i]["date"][:3] + "0"), str(r.get("decade", ""))[:4]
    g[S[i]["date"][:3] + "0s"].append((gs.isdigit() and int(gs) == t, gs.isdigit() and abs(int(gs) - t) <= 10))
with open(f"{D}/decade_guess.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["decade", "turns", "exact_pct", "within_one_pct"])
    for d, xs in sorted(g.items()):
        w.writerow([d, len(xs), round(100 * sum(a for a, _ in xs) / len(xs)), round(100 * sum(b for _, b in xs) / len(xs))])
for f in ("facade", "groups", "minister_scores"):
    shutil.copy(f"full/{f}.csv", f"{D}/{f}.csv")
print("wrote", sorted(p.split("/")[-1] for p in glob.glob(f"{D}/*.csv")))
