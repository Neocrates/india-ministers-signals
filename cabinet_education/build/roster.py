"""Parse Cabinet-rank ministers from cached Wikipedia ministry pages -> roster_raw.csv.

One row per (government, minister, portfolio stint). Only the Cabinet section is read:
parsing stops at the first 'Ministers of State' / 'Deputy' / 'Parliamentary Secretaries' heading.
"""
import csv, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE.parent / "raw" / "ministries"

# (wiki page, government label, PM, start, end)
GOVS = [
    ("First_Nehru_ministry", "Nehru (1947-52)", "Jawaharlal Nehru", "1947-08-15", "1952-04-15"),
    ("Second_Nehru_ministry", "Nehru I (1952-57)", "Jawaharlal Nehru", "1952-04-15", "1957-04-17"),
    ("Third_Nehru_ministry", "Nehru II (1957-62)", "Jawaharlal Nehru", "1957-04-17", "1962-04-02"),
    ("Fourth_Nehru_ministry", "Nehru III (1962-64)", "Jawaharlal Nehru", "1962-04-02", "1964-05-27"),
    ("First_Nanda_ministry", "Nanda acting (1964)", "Gulzarilal Nanda", "1964-05-27", "1964-06-09"),
    ("Shastri_ministry", "Shastri (1964-66)", "Lal Bahadur Shastri", "1964-06-09", "1966-01-11"),
    ("Second_Nanda_ministry", "Nanda acting (1966)", "Gulzarilal Nanda", "1966-01-11", "1966-01-24"),
    ("First_Indira_Gandhi_ministry", "Indira I (1966-67)", "Indira Gandhi", "1966-01-24", "1967-03-13"),
    ("Second_Indira_Gandhi_ministry", "Indira II (1967-71)", "Indira Gandhi", "1967-03-13", "1971-03-18"),
    ("Third_Indira_Gandhi_ministry", "Indira III (1971-77)", "Indira Gandhi", "1971-03-18", "1977-03-24"),
    ("Desai_ministry", "Desai (1977-79)", "Morarji Desai", "1977-03-24", "1979-07-28"),
    ("Charan_Singh_ministry", "Charan Singh (1979-80)", "Charan Singh", "1979-07-28", "1980-01-14"),
    ("Fourth_Indira_Gandhi_ministry", "Indira IV (1980-84)", "Indira Gandhi", "1980-01-14", "1984-10-31"),
    ("First_Rajiv_Gandhi_ministry", "Rajiv I (1984)", "Rajiv Gandhi", "1984-10-31", "1984-12-31"),
    ("Second_Rajiv_Gandhi_ministry", "Rajiv II (1984-89)", "Rajiv Gandhi", "1984-12-31", "1989-12-02"),
    ("V._P._Singh_ministry", "V.P. Singh (1989-90)", "V. P. Singh", "1989-12-02", "1990-11-10"),
    ("Chandra_Shekhar_ministry", "Chandra Shekhar (1990-91)", "Chandra Shekhar", "1990-11-10", "1991-06-21"),
    ("Narasimha_Rao_ministry", "Narasimha Rao (1991-96)", "P. V. Narasimha Rao", "1991-06-21", "1996-05-16"),
    ("First_Vajpayee_ministry", "Vajpayee I (1996)", "Atal Bihari Vajpayee", "1996-05-16", "1996-06-01"),
    ("Deve_Gowda_ministry", "Deve Gowda (1996-97)", "H. D. Deve Gowda", "1996-06-01", "1997-04-21"),
    ("Gujral_ministry", "Gujral (1997-98)", "I. K. Gujral", "1997-04-21", "1998-03-19"),
    ("Second_Vajpayee_ministry", "Vajpayee II (1998-99)", "Atal Bihari Vajpayee", "1998-03-19", "1999-10-13"),
    ("Third_Vajpayee_ministry", "Vajpayee III (1999-2004)", "Atal Bihari Vajpayee", "1999-10-13", "2004-05-22"),
    ("First_Manmohan_Singh_ministry", "Manmohan I (2004-09)", "Manmohan Singh", "2004-05-22", "2009-05-22"),
    ("Second_Manmohan_Singh_ministry", "Manmohan II (2009-14)", "Manmohan Singh", "2009-05-22", "2014-05-26"),
    ("First_Modi_ministry", "Modi I (2014-19)", "Narendra Modi", "2014-05-26", "2019-05-30"),
    ("Second_Modi_ministry", "Modi II (2019-24)", "Narendra Modi", "2019-05-30", "2024-06-09"),
    ("Third_Modi_ministry", "Modi III (2024-)", "Narendra Modi", "2024-06-09", ""),
]

STOP = re.compile(r"^=+\s*(Ministers? of State|Deputy Minister|Parliamentary Secretar|Minister of State|References|See also|Demographics|Notes)", re.I | re.M)
START = re.compile(r"^=+\s*(Cabinet[^=]*|Council of [Mm]inisters|List of [Mm]inisters|Ministry|Composition|Ministers|List of Council of Ministers)\s*=+\s*$", re.M)


def clean(s):
    s = re.sub(r"<ref[^>]*/>", "", s)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"\{\{(?:ref label|efn|refn|sfn|note label)[^{}]*\}\}", "", s, flags=re.I)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<br\s*/?>", "; ", s)
    s = re.sub(r"<[^>]+>|'''|''|&nbsp;", " ", s)
    return re.sub(r"\s+", " ", s).strip(" ;")


def link_target(s):
    m = re.search(r"\[\[([^\]|#]+)", s)
    return m.group(1).strip() if m else clean(s)


def cabinet_section(w):
    m = START.search(w)
    start = m.start() if m else 0
    first_tbl = w.find("{{Cabinet table minister", start)
    stop = STOP.search(w, first_tbl if first_tbl > 0 else start)
    return w[start: stop.start() if stop else len(w)]


def templates(sec):
    out, i = [], 0
    while True:
        i = sec.find("{{Cabinet table minister", i)
        if i < 0:
            return out
        depth, j = 0, i
        while j < len(sec):
            if sec.startswith("{{", j):
                depth += 1; j += 2; continue
            if sec.startswith("}}", j):
                depth -= 1; j += 2
                if depth == 0:
                    break
                continue
            j += 1
        out.append(sec[i:j]); i = j


def fields(t):
    d = {}
    for m in re.finditer(r"^\s*\|\s*([a-z0-9_]+)\s*=(.*?)(?=^\s*\|\s*[a-z0-9_]+\s*=|\}\}\s*\Z)", t, re.M | re.S):
        d[m.group(1)] = m.group(2).strip()
    return d


def main():
    rows = []
    for page, gov, pm, gs, ge in GOVS:
        w = (RAW / f"{page}.wiki").read_text()
        sec = cabinet_section(w)
        for t in templates(sec):
            f = fields(t)
            title = clean(f.get("title", ""))
            for k in sorted({int(m.group(1)) for k in f for m in [re.match(r"minister(\d+)$", k)] if m}):
                raw = f.get(f"minister{k}", "")
                if not raw.strip():
                    continue
                rows.append({
                    "government": gov, "pm": pm, "gov_start": gs, "gov_end": ge,
                    "wiki_title": link_target(raw), "name": clean(raw),
                    "portfolio": title,
                    "term_start": clean(f.get(f"minister{k}_termstart", "")),
                    "term_end": clean(f.get(f"minister{k}_termend", "")),
                    "party": clean(f.get(f"minister{k}_party", "")),
                    "remarks": clean(f.get(f"minister{k}_remarks", "") or f.get(f"minister{k}_ref", "") or f.get("remarks", "")),
                    "source_page": f"https://en.wikipedia.org/wiki/{page}",
                })
        print(f"{gov:28s} stints={sum(r['government']==gov for r in rows):4d} people={len({r['wiki_title'] for r in rows if r['government']==gov})}", file=sys.stderr)
    junior = re.compile(r"Minister of State|MoS|Deputy Minister|\bI/C\b|Independent Charge", re.I)
    for r in rows:
        r["junior_flag"] = "Y" if junior.search(r["remarks"] + " " + r["portfolio"]) and not re.search(r"Prime Minister", r["portfolio"]) else ""
    out = HERE.parent / "build" / "roster_raw.csv"
    with open(out, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader(); wr.writerows(rows)
    print(f"{len(rows)} stints, {len({r['wiki_title'] for r in rows})} distinct people -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
