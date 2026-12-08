"""Check sets drawn from turns already scored by Haiku (seeded, stratified by decade).
  python3 build/checks.py make     -> full/check/sonnet_in/, para_in/, guess_in/
  python3 build/checks.py add202 -> full/check/sonnet_in/c202_bNN.txt: 60 more 2020s turns for the Sonnet re-score
  python3 build/checks.py para202 -> 60 more 2020s turns: para_chunks/c202_NN.txt and guess_in/c202_bNN.txt
  python3 build/checks.py para202_assemble -> para_score_in/c202_bNN.txt from para_json/c202_NN.json
  python3 build/checks.py report
"""
import collections, glob, gzip, json, random, re, statistics as st, sys, textwrap
from pathlib import Path
F = Path("full"); C = F / "check"
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
UN = {"reply", "supplementary", "exchange"}
PER_DEC_SONNET, PER_DEC_PARA, PER = 30, 30, 25

def blocks():
    out = {}
    for f in sorted((F / "score_in").glob("*.txt")):
        for part in f.read_text(encoding="utf-8").split("##### ")[1:]:
            out[part.split("\n", 1)[0].strip()] = "##### " + part
    return out

def haiku():
    H = {}
    for f in sorted((F / "score_out").glob("*.json")):
        for r in json.load(open(f, encoding="utf-8")): H[r["id"]] = r
    return H

def sample_meta():
    S = {}
    for p in F.glob("sample_*.jsonl.gz"):
        for l in gzip.open(p, "rt", encoding="utf-8"):
            r = json.loads(l); S[r["id"]] = r
    return S

def write(folder, items):
    d = C / folder; d.mkdir(parents=True, exist_ok=True)
    (C / folder.replace("_in", "_out")).mkdir(exist_ok=True)
    for k in range(0, len(items), PER):
        (d / f"b{k // PER:02d}.txt").write_text("\n".join(items[k:k + PER]), encoding="utf-8")
    print(folder, len(items), "items")

def make():
    B, H, S = blocks(), haiku(), sample_meta()
    rnd = random.Random(20261204)
    by = collections.defaultdict(list)
    for i, r in sorted(H.items()):
        if i in S and i in B and r.get("scorable") and r.get("turn_type") in UN:
            by[S[i]["date"][:3]].append(i)
    son, para = [], []
    for d in sorted(by):
        ids = by[d][:]; rnd.shuffle(ids)
        son += ids[:PER_DEC_SONNET]; para += ids[PER_DEC_SONNET:PER_DEC_SONNET + PER_DEC_PARA]
    rnd.shuffle(son); rnd.shuffle(para)
    write("sonnet_in", [B[i] for i in son])
    write("para_in", [B[i] for i in para])
    write("guess_in", [B[i] for i in para])
    json.dump({"sonnet": son, "para": para}, open(C / "ids.json", "w"))

def add202(n=60):
    """The 2020s were scored after the check sets were drawn. Draw them separately (own seed), leaving the earlier sets as they were."""
    B, H, S = blocks(), haiku(), sample_meta()
    ids = sorted(i for i, r in H.items() if i in S and i in B and S[i]["date"][:3] == "202" and r.get("scorable") and r.get("turn_type") in UN)
    random.Random(20261205).shuffle(ids); ids = ids[:n]
    d = C / "sonnet_in"
    for k in range(0, len(ids), PER):
        (d / f"c202_b{k // PER:02d}.txt").write_text("\n".join(B[i] for i in ids[k:k + PER]), encoding="utf-8")
    j = json.load(open(C / "ids.json")); j["sonnet_202"] = ids; json.dump(j, open(C / "ids.json", "w"))
    print("2020s sonnet set", len(ids), "turns; languages", collections.Counter(H[i].get("language") for i in ids))

def _ids202():
    B, H, S = blocks(), haiku(), sample_meta()
    ids = sorted(i for i, r in H.items() if i in S and i in B and S[i]["date"][:3] == "202" and r.get("scorable") and r.get("turn_type") in UN)
    random.Random(20261205).shuffle(ids)
    return B, H, ids


def para202(n=60):
    """2020s paraphrase and decade-guess sets: the next n turns after the Sonnet set in the same seeded order, so the sets don't overlap.
    Writes turn-only chunks of 6 for the paraphrase (para_chunks/c202_NN.txt) and full blocks for the guess (guess_in/c202_bNN.txt)."""
    B, H, ids = _ids202()
    ids = ids[60:60 + n]
    for k in range(0, len(ids), 6):
        (C / "para_chunks" / f"c202_{k // 6:02d}.txt").write_text(
            "\n".join(f"##### {i}\nTURN:\n" + B[i].split("\n\nTURN:\n", 1)[1] for i in ids[k:k + 6]), encoding="utf-8")
    for k in range(0, len(ids), PER):
        (C / "guess_in" / f"c202_b{k // PER:02d}.txt").write_text("\n".join(B[i] for i in ids[k:k + PER]), encoding="utf-8")
    j = json.load(open(C / "ids.json")); j["para_202"] = ids; json.dump(j, open(C / "ids.json", "w"))
    print("2020s paraphrase/guess set", len(ids), "turns; languages", collections.Counter(H[i].get("language") for i in ids))


def para202_assemble():
    """Put each plain paraphrase back with the turn's original context, for Haiku to score: para_score_in/c202_bNN.txt."""
    B = blocks()
    P = {r["id"]: r["turn"] for f in sorted((C / "para_json").glob("c202_*.json")) for r in json.load(open(f, encoding="utf-8"))}
    ids = [i for i in json.load(open(C / "ids.json"))["para_202"] if i in P]
    wrap = lambda t: "\n".join(textwrap.wrap(" ".join(t.split()), 110, break_long_words=False))
    items = [B[i].split("\n\nTURN:\n", 1)[0] + "\n\nTURN:\n" + wrap(P[i]) + "\n" for i in ids]
    for k in range(0, len(items), PER):
        (C / "para_score_in" / f"c202_b{k // PER:02d}.txt").write_text("\n".join(items[k:k + PER]), encoding="utf-8")
    print("assembled", len(items), "of", len(json.load(open(C / "ids.json"))["para_202"]))


def load(folder):
    R = {}
    for f in sorted((C / folder).glob("*.json")):
        for r in json.load(open(f, encoding="utf-8")): R[r["id"]] = r
    return R

def m(r):
    v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
    return sum(v) / len(v) if v else None

def report():
    H, S = haiku(), sample_meta()
    dec = lambda i: S[i]["date"][:3] + "0s"
    son = load("sonnet_out")
    print("SONNET vs HAIKU on", len(son), "unscripted turns")
    g = collections.defaultdict(list)
    for i, r in son.items():
        if r.get("scorable") and m(r) is not None and m(H[i]) is not None:
            g[dec(i)].append((m(H[i]), m(r)))
    for d in sorted(g):
        print(f"  {d} n {len(g[d]):3d} haiku {st.mean(a for a, _ in g[d]):.2f} sonnet {st.mean(b for _, b in g[d]):.2f} gap {st.mean(a - b for a, b in g[d]):+.2f}")
    for s in SC:
        xs = [(H[i][s], r[s]) for i, r in son.items() if isinstance(r.get(s), int) and isinstance(H[i].get(s), int)]
        if xs:
            byd = collections.defaultdict(list)
            for i, r in son.items():
                if isinstance(r.get(s), int) and isinstance(H[i].get(s), int): byd[dec(i)].append(r[s])
            print(f"  sonnet {s:20s} " + " ".join(f"{d}:{st.mean(v):.2f}" for d, v in sorted(byd.items())))
    ps = load("para_score_out")
    print("\nPARAPHRASE: original (Haiku) vs plain paraphrase (Haiku), mean of six scales")
    g = collections.defaultdict(list)
    for i, r in ps.items():
        if r.get("scorable") and m(r) is not None and m(H[i]) is not None:
            g[dec(i)].append((m(H[i]), m(r)))
    for d in sorted(g):
        print(f"  {d} n {len(g[d]):3d} original {st.mean(a for a, _ in g[d]):.2f} paraphrase {st.mean(b for _, b in g[d]):.2f} change {st.mean(b - a for a, b in g[d]):+.2f}")
    gu = load("guess_out")
    print("\nGUESS THE DECADE on", len(gu))
    ok = near = 0; conf = collections.Counter()
    for i, r in gu.items():
        t = int(dec(i)[:4]); gs = str(r.get("decade", ""))[:4]
        if gs.isdigit():
            ok += int(gs) == t; near += abs(int(gs) - t) <= 10; conf[(dec(i), gs + "s")] += 1
    if gu:
        print(f"  exact {ok / len(gu):.0%}  within one decade {near / len(gu):.0%}  (chance exact about 14%)")
        for d in sorted({k[0] for k in conf}):
            print("  ", d, "->", {k[1]: v for k, v in sorted(conf.items()) if k[0] == d})



# ---- blind check: era-scrubbed turns scored by Opus (stand-in for human blind scoring, which needs people) ----
BL = C / "blind"
BLIND_DECS, BLIND_PER = ["195", "200", "201", "202"], 35

def blind():
    """35 unscripted Lok Sabha turns per decade (1950s, 2000s, 2010s, 2020s), not in any earlier check set.
    Ids are replaced with neutral codes so the source prefix (L/N) cannot give the era away. Chunks of 7 for the scrub."""
    B, H, S = blocks(), haiku(), sample_meta()
    used = {i for v in json.load(open(C / "ids.json")).values() for i in v}
    pick = []
    for d in BLIND_DECS:
        ids = sorted(i for i, r in H.items() if i in S and i in B and i not in used and S[i]["house"] == "ls"
                     and S[i]["date"][:3] == d and r.get("scorable") and r.get("turn_type") in UN)
        random.Random(20261206).shuffle(ids); pick += ids[:BLIND_PER]
    random.Random(7).shuffle(pick)
    key = {f"z{k:03d}": i for k, i in enumerate(pick)}
    json.dump(key, open(BL / "key.json", "w"), indent=0)
    items = [f"##### {z}\n" + B[i].split("\n", 1)[1] for z, i in key.items()]
    for k in range(0, len(items), 7):
        (BL / "scrub_in" / f"s{k // 7:02d}.txt").write_text("\n".join(items[k:k + 7]), encoding="utf-8")
    print("blind set", len(key), "turns;", collections.Counter(S[i]["date"][:3] + "0s" for i in pick),
          collections.Counter(H[i].get("language") for i in pick))

def blind_assemble():
    R = {r["id"]: r for f in sorted((BL / "scrub_out").glob("*.json")) for r in json.load(open(f, encoding="utf-8"))}
    key = json.load(open(BL / "key.json"))
    wrap = lambda t: "\n".join(textwrap.wrap(" ".join(str(t).split()), 110, break_long_words=False))
    zs = [z for z in key if z in R and R[z].get("turn")]          # z007: the rewrite merged the turn into the context; dropped
    items = [f"##### {z}\nCONTEXT:\n{wrap(R[z]['context'])}\n\nTURN:\n{wrap(R[z]['turn'])}\n" for z in zs]
    for k in range(0, len(items), 20):
        (BL / "score_in" / f"b{k // 20:02d}.txt").write_text("\n".join(items[k:k + 20]), encoding="utf-8")
    for k in range(0, len(items), 35):
        (BL / "guess_in" / f"g{k // 35:02d}.txt").write_text("\n".join(items[k:k + 35]), encoding="utf-8")
    print("assembled", len(items), "of", len(key), "; missing", [z for z in key if z not in R])

def blind_report():
    H, S = haiku(), sample_meta(); key = json.load(open(BL / "key.json"))
    dec = lambda z: S[key[z]]["date"][:3] + "0s"
    O = {r["id"]: r for f in sorted((BL / "score_out").glob("*.json")) for r in json.load(open(f, encoding="utf-8"))}
    G = {r["id"]: r for f in sorted((BL / "guess_out").glob("*.json")) for r in json.load(open(f, encoding="utf-8"))}
    ok = near = 0; conf = collections.Counter()
    for z, r in G.items():
        t = int(dec(z)[:4]); gs = str(r.get("decade", ""))[:4]
        if gs.isdigit(): ok += int(gs) == t; near += abs(int(gs) - t) <= 10; conf[(dec(z), gs + "s")] += 1
    if G:
        print(f"DECADE GUESS on scrubbed text, n {len(G)}: exact {ok/len(G):.0%}, within one decade {near/len(G):.0%} (chance exact 14% over 8 decades, 25% if only these 4)")
        for d in sorted({k[0] for k in conf}): print("  ", d, "->", {k[1]: v for k, v in sorted(conf.items()) if k[0] == d})
    rows = collections.defaultdict(list)
    for z, r in O.items():
        if r.get("scorable") and m(r) is not None and r.get("turn_type") in UN and m(H[key[z]]) is not None:
            rows[dec(z)].append((m(H[key[z]]), m(r), r))
    print("\nOPUS on scrubbed text vs HAIKU on original (unscripted, scorable in both)")
    out = []
    for d in sorted(rows):
        v = rows[d]; f = lambda k: sum(bool(x[2].get(k)) for x in v) / len(v)
        eng = [x[2]["engages_other_side"] for x in v if isinstance(x[2].get("engages_other_side"), int)]
        print(f"  {d} n {len(v):3d} haiku-original {st.mean(a for a,_,_ in v):.2f}  opus-scrubbed {st.mean(b for _,b,_ in v):.2f}"
              f"  engages {st.mean(eng):.2f}  blame {f('blames_others'):.0%}  interrupted {f('heavily_interrupted'):.0%}")
        out.append([d, len(v), round(st.mean(a for a,_,_ in v), 2), round(st.mean(b for _,b,_ in v), 2), round(st.mean(eng), 2), round(f('blames_others'), 2), round(f('heavily_interrupted'), 2)])
    import csv
    with open(BL / "blind_check.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["decade", "turns", "haiku_original", "opus_scrubbed", "opus_engages", "opus_blame", "opus_interrupted"]); w.writerows(out)


if __name__ == "__main__":
    {"make": make, "add202": add202, "para202": para202, "para202_assemble": para202_assemble, "report": report,
     "blind": blind, "blind_assemble": blind_assemble, "blind_report": blind_report}[sys.argv[1]]()
