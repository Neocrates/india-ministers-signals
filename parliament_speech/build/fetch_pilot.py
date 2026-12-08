"""Pilot sample: Lok Sabha sittings from the Internet Archive mirror (OCR text) and the Drive PDF collection.
Usage: python3 build/fetch_pilot.py   (polite: one request at a time, 1 s apart)"""
import csv, json, random, re, subprocess, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW = HERE / "pilot" / "raw"
UA = {"User-Agent": "Mozilla/5.0 (research client)"}
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
random.seed(20261203)


def get(url, dest, timeout=180):
    if dest.exists() and dest.stat().st_size > 1000:
        return True
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            dest.write_bytes(r.read())
        time.sleep(1)
        return True
    except Exception as e:
        print("  FAILED", url, e)
        return False


def ia_sample(per_decade=8, decades=("195", "198", "201")):
    docs = json.load(open(HERE / "ia_lok_sabha_debates_index.json"))["response"]["docs"]
    rows = []
    for d in docs:
        m = re.search(r"\((\d{1,2})-([A-Za-z]{3})-(\d{4})\)", str(d.get("title")))
        if m and m.group(2) in MON:
            rows.append((f"{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}", d["identifier"]))
    out = []
    for dec in decades:
        pool = sorted(r for r in rows if r[0].startswith(dec))
        for date, ident in sorted(random.sample(pool, per_decade)):
            meta = RAW / f"{ident}.meta.json"
            if not get(f"https://archive.org/metadata/{ident}", meta, 60):
                continue
            names = [f["name"] for f in json.load(open(meta)).get("files", [])]
            txt = next((n for n in names if n.endswith("_djvu.txt")), None)
            if not txt:
                print("  no OCR text for", ident); continue
            dest = RAW / f"ia_{date}.txt"
            if get(f"https://archive.org/download/{ident}/{urllib.request.quote(txt)}", dest):
                out.append({"source": "internet_archive", "date": date, "id": ident, "file": dest.name})
    return out


def drive_sample(per_house=3, houses=(14, 17)):
    rows = list(csv.DictReader(open(HERE / "drive_lok_sabha_pdfs_index.csv")))
    out = []
    for h in houses:
        pool = [r for r in rows if int(r["lok_sabha"]) == h]
        for r in random.sample(pool, per_house):
            pdf = RAW / f"drive_ls{h}_{r['file']}"
            if not get(f"https://drive.google.com/uc?export=download&id={r['drive_file_id']}", pdf, 300):
                continue
            txt = pdf.with_suffix(".txt")
            subprocess.run(["pdftotext", str(pdf), str(txt)], check=False)
            out.append({"source": "drive", "date": "", "id": r["drive_file_id"], "file": txt.name, "lok_sabha": h})
    return out


if __name__ == "__main__":
    man = ia_sample() + drive_sample()
    with open(HERE / "pilot" / "manifest.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["source", "date", "lok_sabha", "id", "file"]); w.writeheader(); w.writerows(man)
    print(len(man), "sittings in pilot/manifest.csv")
