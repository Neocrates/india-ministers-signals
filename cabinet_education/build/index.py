"""Build the Cabinet Preparation Index from round-1 (degree) and round-2 (credibility / career) coding.

The index describes what a minister brought to office from OUTSIDE politics. It does not measure competence in office.

Three parts, each 0-100 per person:
  A  Degree level        highest earned qualification (a fixed ladder, A_SCORE)
  Q  Degree credibility  how much that degree can be relied on as evidence of study: where it was earned, less
                         deductions for a degree taken late while already in office and for integrity problems.
                         Only defined for people who hold a degree.
  T  Career              depth of a profession before or outside politics, plus serious scholarly writing

  Index = wA*A + wQ*Q + wT*T, weights summing to 1 (baseline 0.35 / 0.25 / 0.40).
          No degree -> Q does not apply and the other weights are scaled up to sum to 1.
  Gap   = A - T  (positive: the degree runs ahead of anything done with it outside politics)

Two rules are contested, so they are switches (the dashboard exposes both):
  OLD_UNIV_PREMIER   count Allahabad, Calcutta, BHU, Aligarh, Bombay etc. as premier for degrees before 1960 (baseline: yes)
  POLITICS_AS_CAREER count a life in politics or the freedom movement as a Modest career instead of none (baseline: no)

Outputs in ../data: people_index.csv, stints.csv, index_by_government.csv, index_by_year.csv, index_sensitivity.csv
"""
import csv, re, statistics as st, sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"

A_SCORE = {"Below secondary": 0, "Secondary": 25, "Higher secondary": 40, "Undergraduate (incomplete)": 55,
           "Graduate": 75, "Postgraduate": 90, "Doctorate": 100}
DEGREE = ("Graduate", "Postgraduate", "Doctorate")
TIER = {"T1": 100, "T2": 60, "T3": 25}
TIMING_ADJ = {"Late": -20}
INTEGRITY_ADJ = {"Inconsistent": -20, "Disputed": -40}
CAREER = {"None": 0, "Modest": 35, "Substantial": 70, "Distinguished": 100}
SCHOLAR = {"Substantial": 15, "Some": 7}
WEIGHTS = {"baseline": (0.35, 0.25, 0.40), "equal": (1 / 3, 1 / 3, 1 / 3),
           "degree-heavy": (0.50, 0.30, 0.20), "career-heavy": (0.20, 0.20, 0.60)}
ERAS = [("1947-64", 1947, 1964), ("1964-77", 1964, 1977), ("1977-91", 1977, 1991),
        ("1991-2004", 1991, 2004), ("2004-14", 2004, 2014), ("2014-26", 2014, 2027)]

# Cross-slice consistency fixes (brief: college lecturer/professor = Substantial). See INDEX_NOTES.md.
OVERRIDES = {"Pranab Mukherjee": {"career_field": "Academia/Research", "career_level": "Substantial"},
             "Rajnath Singh": {"career_field": "Academia/Research", "career_level": "Substantial"}}

# Institutions the brief lists as premier in any year. A T1 coding with none of these rests on the pre-1960 rule.
LISTED = re.compile(
    r"Oxford|Cambridge|London School|\bLSE\b|\bInns?\b|Temple|Harvard|Yale|Columbia|Princeton|Stanford|\bMIT\b|Massachusetts|"
    r"Chicago|Wharton|Sorbonne|Edinburgh|\bIIT\b|Indian Institute of Technology|\bIIM\b|Indian Institute of Management|AIIMS|"
    r"Indian Institute of Science|Jawaharlal Nehru University|Delhi School|Stephen|Hindu College|Shri Ram|Miranda|Presidency|"
    r"Elphinstone|Xavier|Loyola|Madras Christian|Fergusson|Government Law College|\bILS\b|National Law", re.I)
BASIS_OVERRIDE = {"Triguna Sen": "listed",           # doctorate from Munich
                  "Yashwantrao Chavan": "listed"}    # Law College, Pune is ILS


def t1_basis(tier, institutions, name):
    if tier != "T1":
        return ""
    if name in BASIS_OVERRIDE:
        return BASIS_OVERRIDE[name]
    return "listed" if LISTED.search(institutions or "") else "pre1960_rule"


def scores(p, old_univ_premier=True, politics_as_career=False):
    """p: a people_index row (codings). Returns (A, Q, T), each a number or None."""
    a = A_SCORE.get(p["highest_level"])
    q = None
    tier = p["institution_tier"]
    if tier == "T1" and p["t1_basis"] == "pre1960_rule" and not old_univ_premier:
        tier = "T2"
    # credibility applies only to an earned degree; attending a college without finishing gives nothing to grade
    if p["highest_level"] in DEGREE and tier in TIER:
        if p["credential_integrity"] == "False":
            q = 0
        else:
            q = TIER[tier] + TIMING_ADJ.get(p["degree_timing"], 0) + INTEGRITY_ADJ.get(p["credential_integrity"], 0)
            q = max(0, min(100, q))
    t = None
    # career_level had no Unknown option in the brief; an Unknown career_field means the level was forced -> missing
    if p["career_level"] in CAREER and p["career_field"] not in ("Unknown", "", None):
        base = CAREER[p["career_level"]]
        if politics_as_career and p["career_field"] == "Politics/Activism only":
            base = max(base, CAREER["Modest"])
        t = min(100, base + SCHOLAR.get(p["scholarly_output"], 0))
    return a, q, t


def combine(a, q, t, w):
    if a is None or t is None:
        return None
    parts = [(v, wt) for v, wt in ((a, w[0]), (q, w[1]), (t, w[2])) if v is not None]
    s = sum(wt for _, wt in parts)
    return sum(v * wt for v, wt in parts) / s if s else None


def group(p):
    """Degree x career, the weight-free reading of the gap."""
    if p["highest_level"] not in A_SCORE or p["career_level"] not in CAREER or p["career_field"] in ("Unknown", ""):
        return ""
    deg = p["highest_level"] in DEGREE
    car = p["career_level"] != "None"
    return {(1, 1): "Degree and career", (1, 0): "Degree only", (0, 1): "Career only", (0, 0): "Neither"}[(deg, car)]


def mean(v):
    v = [x for x in v if x is not None and x != ""]
    return round(st.mean(v), 1) if v else ""


def main():
    edu = {r["person_id"]: r for r in csv.DictReader(open(DATA / "people_education.csv", encoding="utf-8"))}
    mbg = list(csv.DictReader(open(DATA / "ministers_by_government.csv", encoding="utf-8")))
    in_roster = {r["person_id"] for r in mbg}
    dropped = [e["name"] for p, e in edu.items() if p not in in_roster]
    if dropped:
        print(f"Not in the Cabinet roster, left out of the index: {dropped}", file=sys.stderr)
    idx = {}
    for f in sorted((HERE / "slices").glob("index_*.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            idx[r["person_id"]] = r
    for r in idx.values():
        r.update(OVERRIDES.get(r["name"], {}))
    first = {}
    for r in mbg:
        first[r["person_id"]] = min(first.get(r["person_id"], 9999), int(r["cabinet_from"][:4]))
    era_of = lambda y: next(n for n, a0, a1 in ERAS if a0 <= y < a1)

    people = {}
    for pid, e in edu.items():
        if pid not in in_roster:
            continue
        x = idx.get(pid, {})
        p = {"person_id": pid, "name": e["name"], "governments": e["governments"], "first_year": first[pid],
             "entry_era": era_of(first[pid]), "highest_level": e["highest_level"],
             "institution_tier": x.get("institution_tier", ""),
             "t1_basis": t1_basis(x.get("institution_tier", ""), e["institutions"], e["name"]),
             "distance_or_open": x.get("distance_or_open", ""), "degree_timing": x.get("degree_timing", ""),
             "credential_integrity": x.get("credential_integrity", ""), "career_field": x.get("career_field", ""),
             "career_level": x.get("career_level", ""), "scholarly_output": x.get("scholarly_output", ""),
             "career_detail": x.get("career_detail", "")}
        a, q, t = scores(p)
        blank = lambda v: "" if v is None else v
        p.update({"A_degree": blank(a), "Q_credibility": blank(q), "T_career": blank(t)})
        v = combine(a, q, t, WEIGHTS["baseline"])
        p["index"] = round(v, 1) if v is not None else ""
        p["_index"] = v
        p["gap"] = (a - t) if a is not None and t is not None else ""
        p["group"] = group(p)
        for k, w in WEIGHTS.items():
            p[f"_idx_{k}"] = combine(a, q, t, w)
        # the two switches, at baseline weights
        p["_idx_no_old_univ"] = combine(*scores(p, old_univ_premier=False), WEIGHTS["baseline"])
        p["_q_no_old_univ"] = scores(p, old_univ_premier=False)[1]
        p["_idx_politics"] = combine(*scores(p, politics_as_career=True), WEIGHTS["baseline"])
        p["confidence_degree"] = e["confidence"]; p["confidence_career"] = x.get("confidence", "")
        people[pid] = p

    pub = [k for k in next(iter(people.values())) if not k.startswith("_")]
    with open(DATA / "people_index.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=pub, extrasaction="ignore")
        w.writeheader(); w.writerows(people.values())

    gsum = {g["government"]: g for g in csv.DictReader(open(DATA / "government_summary.csv", encoding="utf-8"))}
    govs = list(dict.fromkeys(r["government"] for r in mbg))
    with open(DATA / "stints.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["government", "pm", "gov_start", "person_id", "cabinet_from", "cabinet_to"])
        for r in mbg:
            w.writerow([r["government"], gsum[r["government"]]["pm"], gsum[r["government"]]["start"], r["person_id"],
                        r["cabinet_from"], r["cabinet_to"]])

    def agg(ids):
        P = [people[i] for i in ids]
        n = len(P)
        pct = lambda f: round(100 * sum(1 for p in P if f(p)) / n, 1) if n else ""
        G = [p for p in P if p["group"]]
        gp = lambda name: round(100 * sum(1 for p in G if p["group"] == name) / len(G), 1) if G else ""
        return {
            "n": n, "index": mean(p["_index"] for p in P), "A_degree": mean(p["A_degree"] for p in P),
            "Q_credibility": mean(p["Q_credibility"] for p in P), "T_career": mean(p["T_career"] for p in P),
            "gap": mean(p["gap"] for p in P),
            "pct_degree_and_career": gp("Degree and career"), "pct_degree_only": gp("Degree only"),
            "pct_career_only": gp("Career only"), "pct_neither": gp("Neither"),
            "index_old_univ_regular": mean(p["_idx_no_old_univ"] for p in P),
            "Q_old_univ_regular": mean(p["_q_no_old_univ"] for p in P),
            "index_politics_as_career": mean(p["_idx_politics"] for p in P),
            "pct_T1": pct(lambda p: p["institution_tier"] == "T1"),
            "pct_T1_listed": pct(lambda p: p["t1_basis"] == "listed"),
            "pct_distance": pct(lambda p: p["distance_or_open"] == "Y"),
            "pct_late_degree": pct(lambda p: p["degree_timing"] == "Late"),
            "pct_integrity_issue": pct(lambda p: p["credential_integrity"] in ("Inconsistent", "Disputed", "False")),
            "pct_politics_only": pct(lambda p: p["career_field"] == "Politics/Activism only"),
            "pct_substantial_plus": pct(lambda p: p["career_level"] in ("Substantial", "Distinguished")),
            "pct_distinguished": pct(lambda p: p["career_level"] == "Distinguished"),
            "pct_graduate_plus": pct(lambda p: p["highest_level"] in DEGREE),
        }

    out = []
    for g in govs:
        ids = list(dict.fromkeys(r["person_id"] for r in mbg if r["government"] == g))
        m = gsum[g]
        out.append({"government": g, "pm": m["pm"], "start": m["start"], "start_year": int(m["start"][:4]), **agg(ids)})
    with open(DATA / "index_by_government.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

    # yearly snapshot (1 July), using cabinet intervals from ministers_by_government
    yrs = []
    for y in range(1948, 2027):
        d = date(y, 7, 1).isoformat()
        ids = sorted({r["person_id"] for r in mbg if r["cabinet_from"] <= d <= (r["cabinet_to"] or "9999")})
        yrs.append({"year": y, **agg(ids)})
    with open(DATA / "index_by_year.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(yrs[0])); w.writeheader(); w.writerows(yrs)

    # era of FIRST entry to the Cabinet: each person counted once
    sens = []
    for name, _, _ in ERAS:
        P = [p for p in people.values() if p["entry_era"] == name]
        row = {"era": name, "people": len(P), "scored": sum(1 for p in P if p["index"] != "")}
        for k in WEIGHTS:
            row[k] = mean(p[f"_idx_{k}"] for p in P)
        row["old_univ_regular"] = mean(p["_idx_no_old_univ"] for p in P)
        row["politics_as_career"] = mean(p["_idx_politics"] for p in P)
        sens.append(row)
    with open(DATA / "index_sensitivity.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(sens[0])); w.writeheader(); w.writerows(sens)

    print(f"{len(people)} people, {sum(1 for p in people.values() if p['index'] == '')} without an index", file=sys.stderr)
    for s in sens:
        print(s, file=sys.stderr)


if __name__ == "__main__":
    main()
