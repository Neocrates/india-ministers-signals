"""Full run over every downloaded sitting. Mechanical steps only; scoring is done by subagents reading full/score_in/.

  python3 build/full.py match [ls_ia|rs ...]   split + match every sitting  -> full/cand_<src>.jsonl.gz, full/sittings_<src>.csv
  python3 build/full.py sample ls_ia          up to PER_YEAR speech turns per minister per calendar year, seeded
  python3 build/full.py batches ls_ia         mask by script and write full/score_in/bNNNN.txt (PER turns each)
  python3 build/full.py batches rs --new      only turns not yet scored, as full/score_in/rs_n_bNNNN.txt
  python3 build/full.py collect                read full/score_out/*.json -> full/scores.jsonl
"""
import collections, csv, gzip, hashlib, json, random, re, sys, textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from split_speeches import split, not_speech, CHAIR          # noqa: E402
from match_ministers import load_roster, match_sitting, in_office  # noqa: E402

F = HERE / "full"
F.mkdir(exist_ok=True)
SEED, MIN_WORDS, MAX_WORDS, CONTEXT_WORDS, PER_YEAR, PER = 20261203, 150, 3000, 350, 4, 25
DATE = re.compile(r"^(\d{4}-\d{2}-\d{2})_")
INTERRUPT = re.compile(r"interruptions?\)|व्यवधान|uproar|शोरगुल", re.I)


def match(sources, upto=None):
    roster = load_roster()
    for src in sources:
        files = sorted(p for p in (HERE / "raw" / src).glob("*.txt.gz") if not upto or p.name[:4] <= upto)
        out = gzip.open(F / f"cand_{src}.jsonl.gz", "wt", encoding="utf-8")
        st = csv.writer(open(F / f"sittings_{src}.csv", "w", newline=""))
        st.writerow(["file", "date", "words", "turns", "short_turns", "interruption_marks", "minister_turns", "minister_speech_150", "minister_words"])
        for n, p in enumerate(files):
            m = DATE.match(p.name)
            if not m or m.group(1).startswith("0000"):
                continue
            date = m.group(1)
            try:
                text = gzip.open(p, "rt", encoding="utf-8", errors="ignore").read()
            except Exception as e:
                print("unreadable", p.name, e); continue
            turns = split(text)
            pos = {(t["speaker"], t["text"][:120]): i for i, t in enumerate(turns)}
            hits = match_sitting(text, date, roster)
            labels = [t["speaker"] for t in turns]
            freq = collections.Counter(re.findall(r"[\u0900-\u097F]+", text))
            office = [c["name"] for c in in_office(roster, date)]
            toks = sorted(t for t in name_tokens(labels, office) if t.isascii() or (len(t) >= 3 and freq[t] <= 15))
            keep = 0
            for h in hits:
                if h["words"] < MIN_WORDS or h["not_speech"]:
                    continue
                i = pos.get((h["speaker"], h["text"][:120]))
                before, k = [], (i or 0) - 1
                while i is not None and k >= 0 and sum(len(b.split()) for b in before) < CONTEXT_WORDS:
                    before.insert(0, f"{turns[k]['speaker']}: {turns[k]['text']}"); k -= 1
                out.write(json.dumps({"house": "ls" if src.startswith("ls") else "rs", "date": date, "file": p.name,
                                      "person_id": h["person_id"], "minister": h["minister"], "speaker_label": h["speaker"],
                                      "words": h["words"], "context": " ".join(" \n".join(before).split()[-CONTEXT_WORDS:]),
                                      "text": " ".join(h["text"].split()[:MAX_WORDS]),
                                      "mask": toks}, ensure_ascii=False) + "\n")
                keep += 1
            st.writerow([p.name, date, len(text.split()), len(turns), sum(t["words"] < 30 for t in turns), len(INTERRUPT.findall(text)),
                         len(hits), keep, sum(h["words"] for h in hits)])
            if n % 250 == 0:
                print(src, n, "of", len(files), flush=True)
        out.close()
        print(src, "done", flush=True)


def candidates(src):
    for l in gzip.open(F / f"cand_{src}.jsonl.gz", "rt", encoding="utf-8"):
        yield json.loads(l)


def sample(src, upto=None):
    """Per house, per minister, per calendar year: the PER_YEAR turns with the lowest seeded random key.
    The key depends only on the turn's identity, so the draw is deterministic, blind to content, and unchanged if more files arrive."""
    best = collections.defaultdict(list)
    for c in candidates(src):
        if upto and c["date"][:4] > upto:
            continue
        key = random.Random(f"{SEED}|{c['file']}|{c['speaker_label']}|{c['text'][:200]}").random()
        best[(c["person_id"], c["date"][:4])].append((key, c))
    rows = [c for lst in best.values() for _, c in sorted(lst, key=lambda x: x[0])[:PER_YEAR]]
    random.Random(SEED).shuffle(rows)               # eras mixed inside every batch
    pre = {"ls_ia": "L", "rs": "R", "ls_sansad": "N"}[src]
    with gzip.open(F / f"sample_{src}.jsonl.gz", "wt", encoding="utf-8") as fh:
        for i, r in enumerate(rows):
            # Lok Sabha 1952-2018 ids are positional (drawn in one go). The other sources are drawn in stages, so their ids come from the turn itself.
            rid = f"{pre}{i:05d}" if pre == "L" else pre + hashlib.sha1(f"{r['file']}|{r['speaker_label']}|{r['text'][:200]}".encode()).hexdigest()[:9]
            fh.write(json.dumps({"id": rid, **r}, ensure_ascii=False) + "\n")
    yrs = collections.Counter(r["date"][:3] + "0s" for r in rows)
    full_years = sum(len(l) >= PER_YEAR for l in best.values())
    print(src, "minister-years", len(best), f"(full draw in {full_years})", "turns drawn", len(rows), "ministers", len({r['person_id'] for r in rows}))
    print("by decade", dict(sorted(yrs.items())), "words", sum(min(r["words"], MAX_WORDS) for r in rows))


# ------------------------------------------------------------------ masking by script
PARTIES = (r"Indian National Congress|Congress(?:\s*\(\w\))?|Bharatiya Janata Party|B\.?J\.?P\.?|Jana Sangh|Janata(?: Dal| Party)?|Swatantra|"
           r"Communist Party(?: of India)?(?: \(Marxist\))?|C\.?P\.?I\.?(?:\s*\(M\))?|Praja Socialist|Samyukta Socialist|Socialist Party|Lok Dal|"
           r"D\.?M\.?K\.?|A\.?I\.?A\.?D\.?M\.?K\.?|Akali Dal|Telugu Desam|Shiv Sena|Samajwadi Party|Bahujan Samaj Party|B\.?S\.?P\.?|Trinamool|"
           r"Rashtriya Janata Dal|R\.?J\.?D\.?|Nationalist Congress|N\.?C\.?P\.?|Aam Aadmi|Hindu Mahasabha|कांग्रेस|भाजपा|भारतीय जनता पार्टी|जनता दल|समाजवादी पार्टी")
PARTY = re.compile(r"\b(?:" + PARTIES + r")\b")
YEAR = re.compile(r"\b(1[89]\d\d|20\d\d)(?:\s*[-–]\s*\d{2,4})?\b")
DAY = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\b,?|"
                 r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}\b", re.I)
NOT_NAME = set("the minister ministry of and for state deputy prime leader house shri shrimati smt mr mrs dr prof kumari hon chairman speaker "
               "deputy vice president affairs home finance external defence railways law justice health education labour food agriculture "
               "commerce industry industries power steel mines petroleum chemicals communications information broadcasting parliamentary "
               "development rural urban human resource welfare tourism culture civil aviation transport shipping water irrigation planning "
               "science technology energy environment forests textiles coal some several an all member members sir yes no".split())
DEVA_NOT = set("श्री श्रीमती मंत्री मंत्र मंतर्ी माननीय सभापति अध्यक्ष उपाध्यक्ष उपसभापति महोदय प्रधान डा डॉ प्रो कुमारी तथा और के का की".split())


COMMON = {w.strip() for w in open("/usr/share/dict/british-english", encoding="utf-8", errors="ignore") if w.strip().islower()}


def name_tokens(labels, names):
    """Names to mask: every token of the roster names in office that day, plus name tokens from the sitting's speaker labels.
    Label tokens that are ordinary English words are skipped, because OCR sometimes turns prose into a label."""
    toks = {t for n in names for t in re.findall(r"[A-Za-z]{3,}", n) if t.lower() not in NOT_NAME}
    for lab in labels:
        if len(lab.split()) > 9:
            continue
        m = re.search(r"\(([^()]*)\)\s*$", lab)
        if m and re.search(r"minister|मंत", lab, re.I):
            lab = m.group(1)
        else:
            lab = re.sub(r"\([^()]*\)", " ", lab)       # drop constituency
        for t in re.findall(r"[A-Za-z]{3,}|[ऀ-ॿ]{2,}", lab):
            if t.lower() not in NOT_NAME and t not in DEVA_NOT and t.lower() not in COMMON:
                toks.add(t)
    return toks


def mask(text, toks):
    if toks:
        lat = sorted((t for t in toks if t.isascii()), key=len, reverse=True)
        dev = sorted((t for t in toks if not t.isascii()), key=len, reverse=True)
        if lat:
            text = re.sub(r"\b(?:" + "|".join(map(re.escape, lat)) + r")\b", "[NAME]", text, flags=re.I)
        if dev:
            text = re.sub(r"(?<![ऀ-ॿ])(?:" + "|".join(map(re.escape, dev)) + r")(?![ऀ-ॿ])", "[NAME]", text)
    text = PARTY.sub("[PARTY]", text)
    return YEAR.sub("[YEAR]", DAY.sub("[DATE]", text))


def wrap(s):
    return "\n".join(textwrap.wrap(" ".join(s.split()), 110, break_long_words=False)) or "(none)"


def batches(src, new_only=False):
    """new_only: skip turns already in score_out and name the files <src>_n_bNNNN, so a staged draw never
    overwrites or renumbers the batches already scored."""
    d = F / "score_in"
    d.mkdir(exist_ok=True)
    (F / "score_out").mkdir(exist_ok=True)
    done = set()
    if new_only:
        for p in (F / "score_out").glob(f"{src}_*.json"):
            done |= {r["id"] for r in json.load(open(p, encoding="utf-8"))}
    blocks = []
    for l in gzip.open(F / f"sample_{src}.jsonl.gz", "rt", encoding="utf-8"):
        r = json.loads(l)
        if r["id"] in done:
            continue
        toks = set(r["mask"]) | name_tokens([r["speaker_label"]], [r["minister"]])
        blocks.append(f"##### {r['id']}\nCONTEXT:\n{wrap(mask(r['context'], toks))}\n\nTURN:\n{wrap(mask(r['text'], toks))}\n")
    for k in range(0, len(blocks), PER):
        (d / f"{src}{'_n' if new_only else ''}_b{k // PER:04d}.txt").write_text("\n".join(blocks[k:k + PER]), encoding="utf-8")
    print(len(blocks), "turns in", (len(blocks) + PER - 1) // PER, "batches", f"(skipped {len(done)} already scored)" if new_only else "")


def collect():
    n = 0
    with open(F / "scores.jsonl", "w", encoding="utf-8") as fh:
        for p in sorted((F / "score_out").glob("*.json")):
            try:
                for r in json.load(open(p, encoding="utf-8")):
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n"); n += 1
            except Exception as e:
                print("bad", p.name, e)
    print(n, "scores collected")


if __name__ == "__main__":
    cmd = sys.argv[1]
    upto = next((a.split("=")[1] for a in sys.argv if a.startswith("--upto=")), None)
    argv = [a for a in sys.argv if not a.startswith("--")]
    if cmd == "match":
        match(argv[2:] or ["ls_ia", "rs"], upto)
    elif cmd == "collect":
        collect()
    else:
        sample(argv[2], upto) if cmd == "sample" else batches(argv[2], "--new" in sys.argv)
