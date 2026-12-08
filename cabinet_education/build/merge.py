"""Merge roster + coded education -> final datasets and summary tables.

Outputs (in ../data):
  people_education.csv          one row per person (education coding + source)
  ministers_by_government.csv   one row per person x government (the main dataset)
  government_summary.csv        education profile of each government's Cabinet
  yearly_snapshot.csv           Cabinet on 1 July of each year, 1948-2026
"""
import csv, re, sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "data"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
from roster import GOVS  # noqa: E402

LEVELS = ["Below secondary", "Secondary", "Higher secondary", "Undergraduate (incomplete)",
          "Graduate", "Postgraduate", "Doctorate", "Unknown"]
RANK = {l: i for i, l in enumerate(LEVELS)}
GRAD_PLUS = {"Graduate", "Postgraduate", "Doctorate"}
PG_PLUS = {"Postgraduate", "Doctorate"}

# Roster decisions after cross-checking against TCPD-ICoM (Cabinet Secretariat-based, 1990-2021).
# See ROSTER_NOTES.md.
EXCLUDE = {("Chandra Shekhar (1990-91)", "Sanjaya Sinh")}

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}


def parse_date(s, end=False):
    s = (s or "").strip()
    for full in list(MONTHS):
        s = re.sub(rf"\b{full[:3]}\b\.?", full, s, flags=re.I) if len(full) > 3 else s
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", s)
    if m and m.group(2).lower() in MONTHS:
        return date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", s)
    if m and m.group(1).lower() in MONTHS:
        return date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
    m = re.fullmatch(r"([A-Za-z]+)\s+(\d{4})", s)
    if m and m.group(1).lower() in MONTHS:
        return date(int(m.group(2)), MONTHS[m.group(1).lower()], 28 if end else 1)
    m = re.fullmatch(r"(\d{4})", s)
    if m:
        return date(int(m.group(1)), 12 if end else 1, 31 if end else 1)
    return None


def iso(s):
    return date.fromisoformat(s) if s else date(2026, 12, 2)


def main():
    people = {r["wiki_title"]: r for r in csv.DictReader(open(HERE / "people.csv"))}
    coded = {}
    for f in sorted((HERE / "slices").glob("coded_*.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            coded[r["person_id"]] = r
    missing = [p["person_id"] for p in people.values() if p["person_id"] not in coded]
    if missing:
        print(f"WARNING: {len(missing)} people not yet coded: {missing[:10]}...", file=sys.stderr)

    canon = {}
    bios = HERE.parent / "raw" / "bios"
    for f in bios.glob("*.canon"):
        canon[f.stem] = f.read_text().strip()

    roster = list(csv.DictReader(open(HERE / "roster_raw.csv")))
    stints = defaultdict(list)
    for r in roster:
        if r["junior_flag"] == "Y":
            continue
        t = canon.get(r["wiki_title"].replace("/", "_"), r["wiki_title"])
        if (r["government"], t) in EXCLUDE or (r["government"], r["wiki_title"]) in EXCLUDE:
            continue
        stints[(r["government"], t)].append(r)

    gov_meta = {g: (pm, gs, ge) for _, g, pm, gs, ge in GOVS}
    gov_order = [g for _, g, *_ in GOVS]
    edu_cols = ["highest_level", "qualification_detail", "primary_field", "law_degree", "bar_at_law",
                "foreign_educated", "institutions", "source_url", "source_type", "confidence", "notes"]

    # people_education.csv
    with open(OUT / "people_education.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["person_id", "name", "wiki_title", "governments"] + edu_cols)
        for t, p in sorted(people.items(), key=lambda kv: kv[1]["person_id"]):
            c = coded.get(p["person_id"], {})
            w.writerow([p["person_id"], c.get("name", t), t, p["governments"]] + [c.get(k, "") for k in edu_cols])

    # ministers_by_government.csv + interval list for yearly snapshot
    rows, intervals = [], []
    for (gov, t), ss in stints.items():
        p = people.get(t)
        if not p:
            print("WARNING no person for", gov, t, file=sys.stderr); continue
        c = coded.get(p["person_id"], {})
        pm, gs, ge = gov_meta[gov]
        g0, g1 = iso(gs), iso(ge)
        starts = [parse_date(s["term_start"]) or g0 for s in ss]
        ends = [parse_date(s["term_end"], end=True) or g1 for s in ss]
        s0 = max(min(starts), g0); s1 = min(max(ends), g1)
        if s1 < s0:
            s0, s1 = g0, g1
        for a, b in zip(starts, ends):
            intervals.append((max(a, g0), min(b, g1), p["person_id"]))
        rows.append({
            "government": gov, "pm": pm, "person_id": p["person_id"], "name": c.get("name", t),
            "cabinet_from": s0.isoformat(), "cabinet_to": s1.isoformat() if ge or s1 < g1 else "",
            "portfolios": "; ".join(dict.fromkeys(s["portfolio"] for s in ss))[:400],
            "party": next((s["party"] for s in ss if s["party"]), ""),
            **{k: c.get(k, "") for k in edu_cols},
            "roster_source": ss[0]["source_page"],
        })
    rows.sort(key=lambda r: (gov_order.index(r["government"]), r["cabinet_from"], r["name"]))
    with open(OUT / "ministers_by_government.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    def profile(levels, extra):
        n = len(levels)
        known = [l for l in levels if l and l != "Unknown"]
        k = len(known) or 1
        cnt = Counter(levels)
        d = {
            "n_ministers": n, "n_known": len(known),
            "pct_graduate_plus": round(100 * sum(l in GRAD_PLUS for l in known) / k, 1),
            "pct_postgrad_plus": round(100 * sum(l in PG_PLUS for l in known) / k, 1),
            "pct_doctorate": round(100 * sum(l == "Doctorate" for l in known) / k, 1),
            "pct_below_graduate": round(100 * sum(l not in GRAD_PLUS for l in known) / k, 1),
        }
        for l in LEVELS:
            d["n_" + re.sub(r"\W+", "_", l.lower()).strip("_")] = cnt.get(l, 0)
        d.update(extra)
        return d

    # government_summary.csv
    summ = []
    for gov in gov_order:
        gr = [r for r in rows if r["government"] == gov]
        known = [r for r in gr if r["highest_level"] not in ("", "Unknown")]
        k = len(known) or 1
        fields = Counter(r["primary_field"] for r in known)
        pm, gs, ge = gov_meta[gov]
        summ.append({"government": gov, "pm": pm, "start": gs, "end": ge, **profile(
            [r["highest_level"] for r in gr],
            {"pct_law_degree": round(100 * sum(r["law_degree"] == "Y" for r in known) / k, 1),
             "pct_bar_at_law": round(100 * sum(r["bar_at_law"] == "Y" for r in known) / k, 1),
             "pct_foreign_educated": round(100 * sum(r["foreign_educated"] == "Y" for r in known) / k, 1),
             "top_fields": "; ".join(f"{f} {n}" for f, n in fields.most_common(4)),
             "pct_high_confidence": round(100 * sum(r["confidence"] == "High" for r in gr) / (len(gr) or 1), 1)})})
    with open(OUT / "government_summary.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summ[0]))
        w.writeheader(); w.writerows(summ)

    # yearly_snapshot.csv: Cabinet as of 1 July each year
    lvl = {p["person_id"]: coded.get(p["person_id"], {}) for p in people.values()}
    yrs = []
    for y in range(1948, 2027):
        d = date(y, 7, 1)
        ids = sorted({pid for a, b, pid in intervals if a <= d <= b})
        yrs.append({"year": y, **profile([lvl[i].get("highest_level", "") for i in ids], {
            "pct_law_degree": round(100 * sum(lvl[i].get("law_degree") == "Y" for i in ids) / (len(ids) or 1), 1),
            "pct_foreign_educated": round(100 * sum(lvl[i].get("foreign_educated") == "Y" for i in ids) / (len(ids) or 1), 1),
        })})
    with open(OUT / "yearly_snapshot.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(yrs[0]))
        w.writeheader(); w.writerows(yrs)

    print(f"{len(rows)} minister-government rows; {len(people)} people; {len(coded)} coded", file=sys.stderr)
    for s in summ:
        print(f"{s['government']:28s} n={s['n_ministers']:3d} grad+={s['pct_graduate_plus']:5.1f} "
              f"pg+={s['pct_postgrad_plus']:5.1f} law={s['pct_law_degree']:5.1f} foreign={s['pct_foreign_educated']:5.1f} "
              f"unk={s['n_unknown']}", file=sys.stderr)


if __name__ == "__main__":
    main()
