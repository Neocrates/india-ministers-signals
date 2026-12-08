"""The 300-speech trial, run through subagents on the plan instead of the API. Files go in trial/agents/.

  python3 build/trial_agents.py prep_batches     write prep_in/bNN.txt (30 turns each) for Haiku agents
  python3 build/trial_agents.py score_batches    read prep_out/bNN.json, mask, write score_in/pK_bNN.txt for Sonnet agents
  python3 build/trial_agents.py adj_batches      read score_out/, write adj_in/b00.txt for an Opus agent
  python3 build/trial_agents.py report
"""
import collections, json, random, re, statistics as st, sys, textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
T = HERE / "trial"
A = T / "agents"
SEED, MAX_WORDS, PER = 20261203, 3000, 30
SCALES = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
TYPES = {"prepared", "reply", "supplementary", "exchange", "not_a_speech"}


def sample():
    return [json.loads(l) for l in open(T / "sample.jsonl", encoding="utf-8")]


def wrap(s):
    return "\n".join(textwrap.wrap(" ".join(s.split()), 110, break_long_words=False)) or "(none)"


def block(i, ctx, turn, extra=""):
    return f"##### {i}\n{extra}CONTEXT:\n{wrap(ctx)}\n\nTURN:\n{wrap(turn)}\n"


def cut(text):
    return " ".join(text.split()[:MAX_WORDS])


def write_batches(folder, name, blocks):
    d = A / folder
    d.mkdir(parents=True, exist_ok=True)
    for k in range(0, len(blocks), PER):
        (d / f"{name}{k // PER:02d}.txt").write_text("\n".join(blocks[k:k + PER]), encoding="utf-8")
    print(folder, name, (len(blocks) + PER - 1) // PER, "files,", len(blocks), "turns")


def prep_batches():
    write_batches("prep_in", "b", [block(r["id"], r["context"], cut(r["text"])) for r in sample()])
    (A / "prep_out").mkdir(exist_ok=True)


def load_prep():
    out = {}
    for f in sorted((A / "prep_out").glob("b*.json")):
        for r in json.load(open(f, encoding="utf-8")):
            if r.get("turn_type") in TYPES:
                out[r["id"]] = r
    return out


YEAR = re.compile(r"\b(1[89]\d\d|20\d\d)(?:\s*[-–]\s*\d{2,4})?\b")
DATE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\b,?", re.I)


def mask(text, names):
    for n in sorted({n.strip() for n in names if len(n.strip()) >= 3}, key=len, reverse=True):
        text = re.sub(re.escape(n), "[NAME]", text, flags=re.I)
    return YEAR.sub("[YEAR]", DATE.sub("[DATE]", text))


def score_batches():
    P, rows = load_prep(), []
    for r in sample():
        p = P.get(r["id"])
        if p and p["turn_type"] != "not_a_speech" and p.get("damage") != "severe":
            names = list(p.get("mask", [])) + [r["minister"], r["speaker_label"]]
            rows.append((r["id"], block(r["id"], mask(r["context"], names), mask(cut(r["text"]), names), f"TURN TYPE: {p['turn_type']}\n")))
    print("prepared", len(P), "of", len(sample()), "; to score", len(rows))
    for k in (1, 2):
        rnd = random.Random(SEED + k)
        order = rows[:]
        rnd.shuffle(order)                     # each pass sees the turns in different company
        write_batches("score_in", f"p{k}_b", [b for _, b in order])
    (A / "score_out").mkdir(exist_ok=True)


def load_scores():
    by = collections.defaultdict(dict)
    for f in sorted((A / "score_out").glob("p*_b*.json")):
        k = int(f.name[1])
        for r in json.load(open(f, encoding="utf-8")):
            by[r["id"]][k] = r
    return {i: (p[1], p[2]) for i, p in by.items() if 1 in p and 2 in p}


def disagree(a, b):
    if bool(a["scorable"]) != bool(b["scorable"]):
        return True
    return any((a.get(s) is None) != (b.get(s) is None) or (a.get(s) is not None and abs(a[s] - b[s]) > 1) for s in SCALES)


def adj_batches():
    text = {}
    for f in sorted((A / "score_in").glob("p1_b*.txt")):
        for part in f.read_text(encoding="utf-8").split("##### ")[1:]:
            text[part.split("\n", 1)[0].strip()] = part.split("\n", 1)[1]
    blocks = []
    for i, (a, b) in sorted(load_scores().items()):
        if disagree(a, b):
            blocks.append(f"##### {i}\n{text[i]}\nREADER A: {json.dumps(a, ensure_ascii=False)}\nREADER B: {json.dumps(b, ensure_ascii=False)}\n")
    write_batches("adj_in", "b", blocks)
    (A / "adj_out").mkdir(exist_ok=True)


def report():
    smp = {r["id"]: r for r in sample()}
    P, pr = load_prep(), load_scores()
    dec = lambda i: smp[i]["date"][:3] + "0s"
    print("PREP:", len(P), "of", len(smp))
    for f in ("turn_type", "language", "damage", "merged_speakers"):
        print("  ", f, dict(collections.Counter(str(r.get(f)) for r in P.values())))
    by = collections.defaultdict(collections.Counter)
    for i, r in P.items():
        by[dec(i)][r["turn_type"]] += 1
        by[dec(i)]["lang:" + str(r.get("language"))] += 1
        by[dec(i)]["damage:" + str(r.get("damage"))] += 1
    for d in sorted(by):
        print("   ", d, dict(sorted(by[d].items())))
    print("\nAGREEMENT between the two passes:", len(pr), "turns")
    for s in SCALES:
        xs = [(a[s], b[s]) for a, b in pr.values() if a.get(s) is not None and b.get(s) is not None]
        if xs:
            print(f"   {s:20s} n {len(xs):3d}  exact {sum(x == y for x, y in xs) / len(xs):.0%}  within one {sum(abs(x - y) <= 1 for x, y in xs) / len(xs):.0%}"
                  f"  mean {st.mean(x for x, _ in xs):.2f}  spread {dict(sorted(collections.Counter(x for x, _ in xs).items()))}")
    print("   unscorable by both:", sum(not a["scorable"] and not b["scorable"] for a, b in pr.values()),
          " by one only:", sum(bool(a["scorable"]) != bool(b["scorable"]) for a, b in pr.values()),
          " sent to adjudication:", sum(disagree(a, b) for a, b in pr.values()))
    adj = {}
    for f in sorted((A / "adj_out").glob("b*.json")) if (A / "adj_out").exists() else []:
        for r in json.load(open(f, encoding="utf-8")):
            adj[r["id"]] = r
    print("   adjudicated:", len(adj))
    final, rows = {}, []
    for i, (a, b) in pr.items():
        f = adj.get(i) or ({s: None if a.get(s) is None or b.get(s) is None else (a[s] + b[s]) / 2 for s in SCALES} | {"scorable": a["scorable"] and b["scorable"]})
        vals = [f[s] for s in SCALES if f.get(s) is not None]
        if f.get("scorable") and vals:
            final[i] = sum(vals) / len(vals)
            rows.append({"id": i, "date": smp[i]["date"], "house": smp[i]["house"], "minister": smp[i]["minister"], "words": smp[i]["words"],
                         "turn_type": P[i]["turn_type"], "language": P[i].get("language"), "mean": round(final[i], 2),
                         "final": {s: f.get(s) for s in SCALES}, "pass1": a, "pass2": b, "adjudicated": i in adj})
    print("\nMEAN SCORE 0-3 (trial only; too few speeches to read as a finding)")
    for group, keyf in (("decade", dec), ("type", lambda i: P[i]["turn_type"]), ("language", lambda i: str(P[i].get("language"))),
                        ("house", lambda i: smp[i]["house"])):
        g = collections.defaultdict(list)
        for i, v in final.items():
            g[keyf(i)].append(v)
        print("  ", group, {k: f"{st.mean(v):.2f} (n={len(v)})" for k, v in sorted(g.items())})
    un = [i for i in final if P[i]["turn_type"] != "prepared"]
    g = collections.defaultdict(list)
    for i in un:
        g[dec(i)].append(final[i])
    print("   decade, unscripted types only", {k: f"{st.mean(v):.2f} (n={len(v)})" for k, v in sorted(g.items())})
    xs = [(smp[i]["words"], v) for i, v in final.items()]
    mx, my = st.mean(x for x, _ in xs), st.mean(y for _, y in xs)
    print("   correlation of score with turn length: %.2f" % (sum((x - mx) * (y - my) for x, y in xs) / (sum((x - mx) ** 2 for x, _ in xs) * sum((y - my) ** 2 for _, y in xs)) ** .5))
    with open(T / "final.jsonl", "w", encoding="utf-8") as fh:
        for r in sorted(rows, key=lambda r: r["id"]):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    {"prep_batches": prep_batches, "score_batches": score_batches, "adj_batches": adj_batches, "report": report}[sys.argv[1]]()
