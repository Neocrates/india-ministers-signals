"""Find Cabinet ministers' own turns in a sitting. A turn is matched only to a minister who held Cabinet rank on that date.
Conservative: a bare surname is accepted only when the label carries a ministerial office, or the same sitting already
tied that exact label to a minister.   Usage: python3 build/match_ministers.py  (runs on pilot/, prints a summary)"""
import csv, gzip, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ROSTER = HERE.parent / "cabinet_education" / "data" / "ministers_by_government.csv"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_speeches import split, not_speech  # noqa: E402

TITLE = re.compile(r"\b(shri|shrimati|smt|dr|prof|kumari|km|sardar|pandit|pt|maulana|seth|swami|ch|chaudhary|chaudhuri|lala|babu|"
                   r"rajkumari|giani|col|maj|gen|kunwar|raja|begum|acharya|hon|mr|mrs|sir|justice|capt|adv)\b\.?", re.I)
OFFICE = re.compile(r"minister|prime minister|leader of the house", re.I)


def tokens(name):
    name = TITLE.sub(" ", name.lower())
    name = re.sub(r"\(.*?\)", " ", name)
    return [t for t in re.split(r"[^a-z]+", name) if t]


def load_roster():
    rows = []
    for r in csv.DictReader(open(ROSTER, encoding="utf-8")):
        rows.append({"person_id": r["person_id"], "name": r["name"], "tok": tokens(r["name"]),
                     "from": r["cabinet_from"], "to": r["cabinet_to"] or "9999-12-31", "portfolios": r["portfolios"]})
    return rows


def in_office(roster, date):
    seen = {}
    for r in roster:
        if r["from"] <= date <= r["to"]:
            seen[r["person_id"]] = r
    return list(seen.values())


def compatible(label, full):
    """Every label token must match a distinct roster token (equal, or an initial of it); surnames must be equal.
    A spelled-out name may stand for a roster initial only if all the roster's initials are covered."""
    if not label or not full or label[-1] != full[-1]:
        return False
    rest, pool, expanded = label[:-1], list(full[:-1]), False
    for t in rest:
        k = next((i for i, p in enumerate(pool) if p == t or (len(t) == 1 and p.startswith(t))), None)
        if k is None:
            # a spelled-out name against a roster initial: "Jagat Prakash Nadda" for "J. P. Nadda"
            k = next((i for i, p in enumerate(pool) if len(p) == 1 and t.startswith(p)), None)
            expanded = expanded or k is not None
        if k is None:
            # run-together initials, e.g. "tt" for T. T.
            if len(t) <= 3 and pool and all(any(p.startswith(c) for p in pool) for c in t):
                continue
            return False
        pool.pop(k)
    # ...but only when every roster initial is accounted for, so "Anto Antony" is not taken for "A. K. Antony"
    return not (expanded and pool)


_C = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
              ["k","kh","g","gh","n","ch","chh","j","jh","n","t","th","d","dh","n","t","th","d","dh","n","p","ph","b","bh","m","y","r","l","v",
               "sh","sh","s","h"]))   # the nukta (़) is dropped, so ज़ reads as j, फ़ as ph, ड़ as d
_V = {"अ":"a","आ":"a","इ":"i","ई":"i","उ":"u","ऊ":"u","ए":"e","ऐ":"ai","ओ":"o","औ":"au","ऋ":"ri",
      "ा":"a","ि":"i","ी":"i","ु":"u","ू":"u","े":"e","ै":"ai","ो":"o","ौ":"au","ृ":"ri","ं":"n","ँ":"n","ॉ":"o"}
HINDI_TITLE = re.compile(r"श्रीमती|श्री|^\s*ीमती |^\s*ी |^\s*ो\. |डा\S*|डॉ\S*|कुमारी|प्रो\S*|सरदार|पंडित|माननीय|चौधरी|जनरल|कर्नल|\(सेवानिवृत्त\)")
HINDI_OFFICE = re.compile(r"मंत(?:्री|र्ी)")


def romanise(s):
    return "".join(_C.get(ch, _V.get(ch, " " if ch.isspace() else "")) for ch in s)


def skeleton(s):
    s = re.sub(r"[^a-z]", "", s.lower()).replace("w", "v").replace("ee", "i").replace("oo", "u").replace("z", "j")
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"[aeiouy]", "", s).replace("h", "")


def _ratio(a, b):
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio()


def hindi_score(who, c):
    """Best of two readings: the whole name as one consonant skeleton, or name by name
    (so a middle name the roster lacks, as in 'Smriti Zubin Irani', does not block the match)."""
    clean = re.sub(r"\(.*?\)", " ", HINDI_TITLE.sub(" ", who))          # drop the constituency or State in brackets
    sk = skeleton(romanise(clean))
    whole = _ratio(sk, skeleton(" ".join(c["tok"]))) if len(sk) >= 4 else 0
    lab = [skeleton(romanise(w)) for w in clean.split()]
    lab = [x for x in lab if x]
    ros = [skeleton(t) for t in c["tok"] if len(t) > 1]
    ros = [x for x in ros if x]
    if re.match(r"\s*(ी|ीमती|ो\.)\s", who):
        # legacy-font text loses the प्र glyph: प्रधान prints as धान, प्रकाश as काश
        ros2 = [x[2:] if x.startswith("pr") and len(x) > 3 else x for x in ros]
        whole = max(whole, _ratio(sk, "".join(ros2)))
        if _ratio(lab[-1] if lab else "", ros2[-1] if ros2 else "x") > _ratio(lab[-1] if lab else "", ros[-1] if ros else "x"):
            ros = ros2
    by_name = 0
    if len(lab) >= 2 and len(ros) >= 2 and _ratio(lab[-1], ros[-1]) >= 0.8:
        by_name = sum(max(_ratio(r, l) for l in lab) for r in ros) / len(ros)
        if _ratio(lab[0], ros[0]) < 0.75:
            by_name = 0
    return max(whole, by_name)


def hindi_match(who, cands):
    """Match a Devanagari name to a minister in office. Needs a clear, unique best match."""
    scored = sorted(((hindi_score(who, c), c) for c in cands), key=lambda x: -x[0])
    if scored and scored[0][0] >= 0.82 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.12):
        return scored[0][1]
    return None


def person_in_label(label):
    """'The Minister of Food (Shri A. P. Jain)' -> ('Shri A. P. Jain', True);  'Shri Kidwai' -> ('Shri Kidwai', False)."""
    office = bool(OFFICE.search(label))
    m = re.search(r"\(([^()]*)\)\s*$", label)
    if office and m:
        return m.group(1), True
    return re.sub(r"\(.*?\)", " ", label), office


def match_sitting(text, date, roster):
    cands = in_office(roster, date)
    known, out, turns = {}, [], split(text)
    for i, t in enumerate(turns):
        # written answers, papers laid and the like are kept but marked, so sampling can leave them out
        t["not_speech"] = not_speech(t["text"], " ".join(x["text"] for x in turns[max(0, i - 2):i]))
        if re.search(r"[\u0900-\u097F]", t["speaker"]):
            lab = t["speaker"]
            m = re.search(r"\(([^()]*)\)\s*$", lab)
            office = bool(HINDI_OFFICE.search(lab))
            hit = hindi_match(m.group(1) if (office and m) else lab, cands)
            if hit:
                out.append({**t, "person_id": hit["person_id"], "minister": hit["name"], "office_label": office, "date": date})
            continue
        who, office = person_in_label(t["speaker"])
        tok = tokens(who)
        key = " ".join(tok)
        if not tok:
            continue
        hits = [c for c in cands if compatible(tok, c["tok"])]
        pid = None
        if len(hits) == 1 and (len(tok) >= 2 or office):
            pid = hits[0]
            known[key] = pid
        elif key in known:
            pid = known[key]
        if pid:
            out.append({**t, "person_id": pid["person_id"], "minister": pid["name"], "office_label": office, "date": date})
    return out


if __name__ == "__main__":
    roster = load_roster()
    print(f"{'sitting':18s} {'in office':>9s} {'minister turns':>14s} {'>=150w':>6s} {'ministers heard':>15s}")
    allm = []
    for r in csv.DictReader(open(HERE / "pilot" / "manifest.csv")):
        if not r["date"]:
            continue
        text = (HERE / "pilot" / "raw" / r["file"]).read_text(encoding="utf-8", errors="ignore")
        m = match_sitting(text, r["date"], roster)
        long = [x for x in m if x["words"] >= 150]
        allm += m
        print(f"{r['date']:18s} {len(in_office(roster, r['date'])):9d} {len(m):14d} {len(long):6d} {len({x['person_id'] for x in m}):15d}")
    import collections
    c = collections.Counter((x["minister"], x["speaker"][:60]) for x in allm)
    print("\nsample of label -> minister matches:")
    for (name, lab), n in [x for x in c.most_common(400) if re.search(r'[\u0900-\u097F]', x[0][1])][:22]:
        print(f"  {n:4d}  {lab:60s} -> {name}")
