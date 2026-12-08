"""Domain match: do ministers whose background matches the ministry they hold answer better, above all on command of the subject?

Each scored unscripted turn is tied to the cabinet stint the minister held on that date (ministers_by_government.csv),
the stint's portfolios are mapped to domains, the minister's career (and, in the broad version, degree field) to domains,
and a turn is "matched" when the two overlap. Scores are residuals after adjusting for decade, log length, turn type,
language and house (as in facade.py). Uncertainty: bootstrap over ministers (turns of one person move together).
Also a within-person test: ministers seen both in a matched and an unmatched stint.
  python3 build/domain_match.py ls_ia ls_sansad rs   -> full/domain_match.txt, full/domain_match.csv
"""
import csv, collections, glob, gzip, json, math, re, sys
import numpy as np
SC = ["answers_the_point", "gives_reasons", "uses_evidence", "engages_other_side", "specific_policy", "command_of_subject"]
UN = {"reply", "supplementary", "exchange"}
EDU = "../cabinet_education/data/"

PORT = {  # portfolio text -> domain
    "health": r"health|family (welfare|planning)|ayush",
    "law": r"\blaw\b|justice",
    "finance": r"\bfinance\b|planning|disinvestment|economic",
    "agriculture": r"agricultur|\bfood\b|fertili|fisheries|animal husbandry|irrigation|water resources|jal shakti|rural|co-?operation|panchayati",
    "defence": r"defen[cs]e",
    "external": r"external affairs|overseas|commonwealth",
    "education": r"education|human resource",
    "energy": r"\bpower\b|energy|petroleum|\bcoal\b|\bfuel\b|atomic",
    "industry": r"industr|commerce|trade|textile|steel|mines|heavy|chemical|small|corporate|company affairs|consumer|suppl",
    "infrastructure": r"railway|transport|shipping|aviation|highway|urban|works|housing|communications|ports",
    "science": r"scien|space|electronics|information technology|ocean",
    "labour": r"labour|employment",
    "media_culture": r"information and broadcasting|culture|tourism|sport|youth",
    "home": r"home affairs|personnel",
    "social": r"social|welfare|tribal|minorit|women",
}
CAREER = {
    "Medicine": {"health"}, "Law practice": {"law"}, "Judiciary": {"law"},
    "Economics/Finance professional": {"finance"}, "Business/Industry": {"industry", "finance"},
    "Agriculture/Farming": {"agriculture"}, "Military/Police": {"defence", "home"},
    "Civil service/Diplomacy": {"external", "home"}, "Academia/Research": {"education"}, "Teaching (school)": {"education"},
    "Engineering/Technical": {"energy", "infrastructure", "science", "industry"}, "Trade union/Labour": {"labour"},
    "Journalism/Writing": {"media_culture"}, "Arts/Film/Sports": {"media_culture"}, "Social work/NGO": {"social"},
}
DEGREE = {
    "Law": {"law"}, "Medicine": {"health"}, "Social sciences/Economics": {"finance"}, "Commerce/Business": {"finance", "industry"},
    "Engineering/Technology": {"energy", "infrastructure", "science", "industry"}, "Science": {"science", "health", "energy"},
    "Military": {"defence"},
}
DETAIL = {"agriculture": r"farm|agricultur|planter|cultivat|kisan", "health": r"\bdoctor|physician|surgeon|medical practi",
          "industry": r"industrialist|entrepreneur|businessm", "energy": r"engineer", "infrastructure": r"engineer"}

def doms(text):
    return {d for d, rx in PORT.items() if re.search(rx, text, re.I)}

srcs = sys.argv[1:] or ["ls_ia", "ls_sansad", "rs"]
S = {}
for s in srcs:
    for l in gzip.open(f"full/sample_{s}.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(l); S[r["id"]] = r
H = {}
for s in srcs:
    for f in glob.glob(f"full/score_out/{s}_*.json"):
        for r in json.load(open(f, encoding="utf-8")):
            if r.get("id") in S: H[r["id"]] = r
P = {p["person_id"]: p for p in csv.DictReader(open(EDU + "people_index.csv", encoding="utf-8"))}
ST = collections.defaultdict(list)
for m in csv.DictReader(open(EDU + "ministers_by_government.csv", encoding="utf-8")):
    ST[m["person_id"]].append(m)

def background(pid, broad):
    p = P.get(pid, {}); d = set(CAREER.get(p.get("career_field", ""), set()))
    for dk, rx in DETAIL.items():
        if broad and re.search(rx, p.get("career_detail", ""), re.I): d.add(dk)
    if broad:
        for m in ST[pid]: d |= DEGREE.get(m["primary_field"], set())
    return d

rows = []
for i, r in H.items():
    v = [r[k] for k in SC if isinstance(r.get(k), (int, float))]
    if not (r.get("scorable") and r.get("turn_type") in UN and v): continue
    s = S[i]; d = s["date"]
    stint = [m for m in ST[s["person_id"]] if m["cabinet_from"] <= d <= (m["cabinet_to"] or "9999")]
    if not stint or any(re.search(r"prime minister", m["portfolios"], re.I) for m in stint): continue
    pd = set().union(*(doms(m["portfolios"]) for m in stint))
    if not pd: continue
    rows.append(dict(id=i, pid=s["person_id"], stint=stint[0]["government"], dec=d[:3], w=s["words"], t=r["turn_type"],
                     lang=r.get("language"), house=s["house"], pdoms=pd, single=len(pd) == 1, m=sum(v) / len(v),
                     strict=bool(background(s["person_id"], False) & pd), broad=bool(background(s["person_id"], True) & pd),
                     **{k: r.get(k) for k in SC}))
decs = sorted({r["dec"] for r in rows})
def X(r):
    return [1, math.log(r["w"]), r["t"] == "supplementary", r["t"] == "exchange", r["lang"] != "english", r["house"] == "rs"] + [r["dec"] == x for x in decs[1:]]
def resid(key, rr):
    rr = [r for r in rr if r[key] is not None]
    A = np.array([X(r) for r in rr], float); y = np.array([r[key] for r in rr], float)
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    return rr, y - A @ b

out, lines = [], []
def say(t): print(t); lines.append(t)
say(f"unscripted turns tied to a cabinet stint (PM stints dropped): {len(rows)}; ministers {len({r['pid'] for r in rows})}")
for flag in ("strict", "broad"):
    for subset_name, subset in (("all stints", rows), ("single-domain stints", [r for r in rows if r["single"]])):
        nm = sum(r[flag] for r in subset); pm = len({r["pid"] for r in subset if r[flag]})
        say(f"\n[{flag} match = {'career only' if flag == 'strict' else 'career, career detail or degree field'}; {subset_name}] matched turns {nm} of {len(subset)}, ministers with a matched stint {pm}")
        for key in ["m"] + SC:
            rr, e = resid(key, subset)
            mt = np.array([r[flag] for r in rr]); pids = np.array([r["pid"] for r in rr])
            diff = e[mt].mean() - e[~mt].mean()
            # bootstrap over ministers
            up = np.unique(pids); idx = {p: np.where(pids == p)[0] for p in up}; rng = np.random.default_rng(1); bs = []
            for _ in range(1000):
                pick = np.concatenate([idx[p] for p in rng.choice(up, len(up))])
                a, b = e[pick][mt[pick]], e[pick][~mt[pick]]
                if len(a) and len(b): bs.append(a.mean() - b.mean())
            lo, hi = np.percentile(bs, [2.5, 97.5])
            # within person: people with both matched and unmatched turns
            g = collections.defaultdict(lambda: [[], []])
            for r, x in zip(rr, e): g[r["pid"]][int(r[flag])].append(x)
            both = [(np.mean(v[1]) - np.mean(v[0])) for v in g.values() if len(v[0]) >= 3 and len(v[1]) >= 3]
            wp = (f"within-person {np.mean(both):+.2f} (n={len(both)} ministers)" if len(both) >= 5 else f"within-person n={len(both)}")
            say(f"  {key:20s} matched minus unmatched {diff:+.3f} [{lo:+.3f}, {hi:+.3f}]  {wp}")
            out.append([flag, subset_name, key, nm, len(subset), round(diff, 3), round(lo, 3), round(hi, 3), len(both), round(float(np.mean(both)), 3) if both else ""])
# who is matched, by domain
say("\nMatched turns by portfolio domain (broad, all stints):")
c = collections.Counter(d for r in rows if r["broad"] for d in (r["pdoms"] & background(r["pid"], True)))
say("  " + ", ".join(f"{k} {v}" for k, v in c.most_common()))
open("full/domain_match.txt", "w").write("\n".join(lines) + "\n")
with open("full/domain_match.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["match", "subset", "measure", "matched_turns", "turns", "diff", "ci_low", "ci_high", "within_person_n", "within_person_diff"]); w.writerows(out)
