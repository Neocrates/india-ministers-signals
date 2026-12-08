"""Fetch each Cabinet minister's Wikipedia article (batched) and extract education evidence.

Outputs:
  raw/bios/<title>.wiki            cached article wikitext
  build/people.csv                 one row per person: canonical title, govts, roster names
  build/evidence.jsonl             infobox education fields + education-bearing sentences
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIOS = HERE.parent / "raw" / "bios"
BIOS.mkdir(parents=True, exist_ok=True)
API = "https://en.wikipedia.org/w/api.php"
UA = "NeocratesResearch/0.1 (academic research on Indian cabinet education)"
JUNIOR = re.compile(r"Minister of State|MoS|Deputy Minister|\bI/C\b|Independent Charge", re.I)


def api(params):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2})
    delay = 3
    for _ in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            print("  retry:", e, file=sys.stderr); time.sleep(delay); delay *= 2
    raise RuntimeError("api failed")


def fname(t):
    return BIOS / (t.replace("/", "_") + ".wiki")


def fetch_all(titles):
    todo = [t for t in titles if not fname(t).exists()]
    resolved = {}
    for i in range(0, len(todo), 40):
        batch = todo[i:i + 40]
        d = api({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main",
                 "redirects": 1, "titles": "|".join(batch)})
        q = d.get("query", {})
        back = {t: t for t in batch}
        for n in q.get("normalized", []): back[n["to"]] = back.get(n["from"], n["from"])
        for r in q.get("redirects", []): back[r["to"]] = back.get(r["from"], r["from"])
        for p in q.get("pages", []):
            src = back.get(p["title"], p["title"])
            txt = p["revisions"][0]["slots"]["main"]["content"] if "revisions" in p else "MISSING"
            fname(src).write_text(txt)
            (BIOS / (src.replace("/", "_") + ".canon")).write_text(p["title"])
        for t in batch:  # anything the batch didn't map back: fetch singly
            if not fname(t).exists():
                d1 = api({"action": "parse", "page": t, "prop": "wikitext", "redirects": 1})
                fname(t).write_text(d1.get("parse", {}).get("wikitext", "") or "MISSING")
                (BIOS / (t.replace("/", "_") + ".canon")).write_text(d1.get("parse", {}).get("title", t))
                time.sleep(1)
        print(f"fetched {i + len(batch)}/{len(todo)}", file=sys.stderr)
        time.sleep(2)


def strip(s):
    s = re.sub(r"<ref[^>]*/>", "", s)
    s = re.sub(r"<ref[^>]*>.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"\{\{(?:cite|citation|sfn|efn|refn)[^{}]*\}\}", "", s, flags=re.I)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"<br\s*/?>", "; ", s)
    s = re.sub(r"<[^>]+>|'''|''", "", s)
    return re.sub(r"[ \t]+", " ", s)


EDU_FIELDS = re.compile(r"^\s*\|\s*(education|alma_mater|alma mater|qualification|profession|occupation)\s*=(.*)$", re.M | re.I)
EDU_WORDS = re.compile(
    r"\b(educat\w*|graduat\w*|degree|B\.?\s?A\b|B\.?\s?Sc|B\.?\s?Com|LL\.?\s?B|LL\.?\s?M|M\.?\s?A\b|M\.?\s?Sc|Ph\.?\s?D|"
    r"doctorate|D\.?\s?Litt|M\.?B\.?B\.?S|B\.?\s?E\b|B\.?\s?Tech|M\.?B\.?A|bar(?:rister)?[- ]at[- ]law|called to the bar|"
    r"Inner Temple|Middle Temple|Lincoln's Inn|Gray's Inn|matriculat\w*|matric|intermediate|studied|schooling|"
    r"school|college|universit\w*|alumn\w*|dropped out|did not complete|high school|class \d+|\d+th (?:class|standard|pass)|"
    r"illiterate|self-taught|Sandhurst|Cambridge|Oxford|honorary)\b", re.I)


def evidence(wt):
    info = []
    for m in EDU_FIELDS.finditer(wt):
        v = strip(m.group(2)).strip()
        if v:
            info.append(f"{m.group(1).strip()}: {v[:300]}")
    body = strip(re.sub(r"\{\{[Ii]nfobox.*?\n\}\}", "", wt, count=1, flags=re.S))
    body = re.sub(r"\{\{[^{}]*\}\}", "", body)
    body = body.split("==References==")[0].split("== References ==")[0]
    sents = re.split(r"(?<=[.!?])\s+|\n+", body)
    hits = []
    for s in sents:
        s = s.strip()
        if 25 < len(s) < 600 and EDU_WORDS.search(s) and not s.startswith(("[[Category", "Category:", "|", "*{{", "{{")):
            hits.append(s)
    # keep the most education-dense sentences first, cap volume
    hits.sort(key=lambda s: -len(EDU_WORDS.findall(s)))
    return info, hits[:8]


def main():
    rows = list(csv.DictReader(open(HERE / "roster_raw.csv")))
    by = defaultdict(list)
    for r in rows:
        by[(r["government"], r["wiki_title"])].append(r)
    cabinet = {k for k, v in by.items() if any(r["junior_flag"] != "Y" for r in v)}
    titles = sorted({t for _, t in cabinet})
    fetch_all(titles)

    people = defaultdict(lambda: {"govs": [], "names": set(), "titles": set()})
    for gov, t in cabinet:
        canon_f = BIOS / (t.replace("/", "_") + ".canon")
        canon = canon_f.read_text() if canon_f.exists() else t
        p = people[canon]
        p["govs"].append(gov)
        p["titles"].add(t)
        p["names"].update(r["name"] for r in by[(gov, t)])

    gov_order = [g for g in dict.fromkeys(r["government"] for r in rows)]
    with open(HERE / "people.csv", "w", newline="") as fh, open(HERE / "evidence.jsonl", "w") as ev:
        w = csv.writer(fh)
        w.writerow(["person_id", "wiki_title", "governments", "roster_names"])
        for i, (canon, p) in enumerate(sorted(people.items()), 1):
            pid = f"P{i:03d}"
            govs = sorted(set(p["govs"]), key=gov_order.index)
            w.writerow([pid, canon, "; ".join(govs), "; ".join(sorted(p["names"]))])
            wt = fname(sorted(p["titles"])[0]).read_text()
            info, hits = evidence(wt) if wt != "MISSING" else ([], [])
            ev.write(json.dumps({"person_id": pid, "wiki_title": canon, "governments": govs,
                                 "missing_article": wt == "MISSING", "infobox": info, "sentences": hits},
                                ensure_ascii=False) + "\n")
    print(f"{len(people)} people written", file=sys.stderr)


if __name__ == "__main__":
    main()
