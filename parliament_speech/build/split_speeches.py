"""Split a sitting's text into speaker turns and report text quality. Mechanical only: no model.
Usage: python3 build/split_speeches.py            -> pilot/speeches.jsonl + a summary table"""
import csv, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW = HERE / "pilot" / "raw"
TITLES = (r"The |Mr\.? |Shri |Shrimati |Smt\.? |Dr\.? |Prof\.? |Kumari |Km\.? |Sardar |Pandit |Maulana |Seth |Swami |Ch\.? |"
          r"Chaudh\w+ |Lala |Babu |Rajkumari |Giani |Col\.? |Maj\.? |Kunwar |Raja |Begum |Acharya |Hon\.? |An Hon|Some Hon|Several Hon|"
          r"श्री |श्रीमती |डा\S* |कुमारी |प्रो\S* |अध्यक्ष|उपाध्यक्ष|सभापति|माननीय |"
          # recent Rajya Sabha PDFs use a legacy font: conjuncts are lost, so श्री prints as "ी", श्रीमती as "ीमती", प्रो. as "ो."
          r"ी |ीमती |ो\. |उपसभा|साध्वी |चौधरी ")
# also Hindi office labels that start with the ministry, e.g. "विदेश मंत्री (श्रीमती सुषमा स्वराज):"
# a printed question starts "*538. Shri X: Will the Minister ..."; the number is allowed so the question splits off the answer before it
LABEL = re.compile(r"(?m)^[ \t*†]*(?:\*?\d{1,5}\s*\.\s*)?((?:" + TITLES + r")[^:\n]{1,90}(?:\n[^:\n]{1,50})?|[^\n:]{0,80}मंत(?:्री|र्ी)[^\n:]{0,60}\([^)\n]{3,60}\))\s*:(?!\d)", re.I)
# Second pattern, for upper-case English labels that the first misses: the title alone on its line ("SHRI\nB.\nD.\nKHOBARAGADE\n(Maharashtra):"),
# or the colon misread by OCR as ";", " - ", " . " or dropped ("SHRI D. THENGARI; Sir", "SHRI SWARAN SINGH The"). Case-sensitive on purpose.
LABEL2 = re.compile(r"(?m)^[ \t*†]*(?:\*?\d{1,5}\s*\.\s*)?((?:SHRI|SHRIMATI|SHRIMAT!|SMT\.?|MR[.,]|DR\.|PROF\.|KUMARI|THE (?:MINISTER|PRIME|DEPUTY))"
                    r"\s+[A-Z0-9][A-Z0-9.,'()\[\]\s-]{1,90}?(?:\([A-Za-z .]{2,40}\))?)"
                    r"(?:\s*[:;]|\s+[-.]\s|\s*\.\s+(?=Sir\b)|(?<=[A-Z])\s+(?=(?:Sir|The|I|Mr|Madam|My|We|As|This|It|In|May)\s))(?!\d)")
CHAIR = re.compile(r"speaker|chairman|अध्यक्ष|सभापति", re.I)
VOWEL = re.compile(r"[aeiouy]", re.I)


def quality(text):
    toks = re.findall(r"\S+", text)
    if not toks:
        return 0, 0
    deva = sum(1 for t in toks if re.search(r"[ऀ-ॿ]", t))
    lat = [t.strip(".,;:()[]\"'?!-—") for t in toks if re.search(r"[A-Za-z]", t)]
    ok = sum(1 for t in lat if t.isalpha() and (len(t) == 1 and t.lower() in "ai" or len(t) > 1 and VOWEL.search(t)))
    return round(100 * deva / len(toks)), round(100 * ok / len(lat)) if lat else 0


_A = re.compile(r"^\W{0,6}\(?\s*[a-fक-च]\s*\)|^\W{0,6}\(\s*[a-f]\s*\)?\s*(and|to|&)\s*\(", re.I)
_LAID = re.compile(r"statement is (laid|placed)|\blay on the Table|laid on the Table|सभा पटल पर रख|पटल पर रख", re.I)
_MOVE = re.compile(r"^\W{0,6}(Sir,? )?I beg to move\s*:?\s*Page", re.I)
_WRITTEN, _ORAL = re.compile(r"written\s+answers?", re.I), re.compile(r"oral\s+answers?", re.I)


def not_speech(text, before=""):
    """True for a written answer, papers laid on the Table, or a formal amendment list: printed text, not a minister speaking.
    Checked on the 300 model-labelled trial turns: see RESEARCH_LOG.md."""
    head = text[:80]
    if _A.search(head) or _LAID.search(text[:300]) or _MOVE.search(head):
        return True
    near = before[-1500:] + text
    return bool(_WRITTEN.search(near)) and not _ORAL.search(near)


def split(text):
    marks = sorted(list(LABEL.finditer(text)) + list(LABEL2.finditer(text)), key=lambda m: (m.start(), -m.end()))
    keep = []
    for m in marks:                     # where both patterns hit the same label, keep the first
        if not keep or m.start() >= keep[-1].end():
            keep.append(m)
    marks = keep
    turns = []
    for i, m in enumerate(marks):
        body = text[m.end(): marks[i + 1].start() if i + 1 < len(marks) else len(text)]
        sp = " ".join(m.group(1).split())
        if turns and _who(sp) and _who(sp) == _who(turns[-1]["speaker"]):
            # same person again: a running page header or "[Shri X]" continuation, not a new turn
            turns[-1]["text"] += "\n" + body.strip()
            turns[-1]["words"] = len(turns[-1]["text"].split())
            continue
        turns.append({"speaker": sp, "text": body.strip(), "words": len(body.split())})
    return turns


_TT = re.compile(r"\b(SHRI|SHRIMATI|SHRIMAT!|SMT|MR|MRS|DR|PROF|KUMARI|THE)\b", re.I)


def _who(label):
    """Letters of the person's name: from the bracket if the label names an office, otherwise the label without titles."""
    m = re.search(r"\(([^()]*)\)\s*$", label)
    if m and re.search(r"minister|मंत", label, re.I):
        label = m.group(1)
    return re.sub(r"[^A-Za-zऀ-ॿ]", "", _TT.sub("", label)).upper()


def main():
    man = list(csv.DictReader(open(HERE / "pilot" / "manifest.csv")))
    out = open(HERE / "pilot" / "speeches.jsonl", "w", encoding="utf-8")
    print(f"{'sitting':24s} {'words':>7s} {'Hindi%':>6s} {'clean%':>6s} {'turns':>6s} {'>=150w':>6s} {'words in >=150w turns':>10s}")
    for r in man:
        text = (RAW / r["file"]).read_text(encoding="utf-8", errors="ignore")
        turns = split(text)
        long = [t for t in turns if t["words"] >= 150 and not CHAIR.search(t["speaker"])]
        hin, clean = quality(text)
        total = len(text.split())
        cover = round(100 * sum(t["words"] for t in long) / total) if total else 0
        print(f"{r['file'][:24]:24s} {total:7d} {hin:6d} {clean:6d} {len(turns):6d} {len(long):6d} {cover:9d}%")
        for i, t in enumerate(long):
            out.write(json.dumps({"sitting": r["file"], "source": r["source"], "n": i, **t}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
