"""Compare Haiku (one pass, labels its own turn type) with the trial's Sonnet scores on the same turns."""
import json, glob, statistics as st, collections
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
H = {r["id"]: r for f in glob.glob("full/calib/out/*.json") for r in json.load(open(f))}
S = {json.loads(l)["id"]: json.loads(l) for l in open("trial/final.jsonl")}
P = {r["id"]: r for f in glob.glob("trial/agents/prep_out/*.json") for r in json.load(open(f))}
print("haiku rows", len(H), "sonnet final", len(S))
print("turn type agreement with Haiku-prep labels:", sum(H[i].get("turn_type") == P[i]["turn_type"] for i in H if i in P), "of", len(H))
print("haiku type counts", collections.Counter(r.get("turn_type") for r in H.values()))
print("haiku unscorable among sonnet-scored:", sum(not H[i].get("scorable") for i in S if i in H))
both = [i for i in S if i in H and H[i].get("scorable")]
for s in SC:
    xs = [(H[i][s], S[i]["final"][s]) for i in both if H[i].get(s) is not None and S[i]["final"].get(s) is not None]
    if xs:
        print(f"  {s:20s} n {len(xs):3d} exact {sum(round(b) == a for a, b in xs) / len(xs):.0%} within1 {sum(abs(a - b) <= 1 for a, b in xs) / len(xs):.0%} "
              f"haiku {st.mean(a for a, _ in xs):.2f} sonnet {st.mean(b for _, b in xs):.2f}")
def mean(r, ks):
    v = [r[k] for k in ks if r.get(k) is not None]; return sum(v) / len(v) if v else None
pairs = [(mean(H[i], SC), S[i]["mean"]) for i in both if mean(H[i], SC) is not None]
xs, ys = zip(*pairs); mx, my = st.mean(xs), st.mean(ys)
r = sum((x - mx) * (y - my) for x, y in pairs) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5
print(f"turn mean: n {len(pairs)} correlation {r:.2f}  haiku {mx:.2f} sonnet {my:.2f}")
dec = collections.defaultdict(lambda: ([], []))
for i in both:
    m = mean(H[i], SC)
    if m is not None:
        dec[S[i]["date"][:3]][0].append(m); dec[S[i]["date"][:3]][1].append(S[i]["mean"])
print("by decade haiku vs sonnet:", {d + "0s": f"{st.mean(a):.2f}/{st.mean(b):.2f}" for d, (a, b) in sorted(dec.items())})
