"""Download every sitting's text. Resumable: rerun to continue. Keeps gzipped text only (PDFs are deleted after extraction).

  python3 build/fetch_all.py ls_ia      Lok Sabha 1952-2018, OCR text from the Internet Archive mirror of eparlib
  python3 build/fetch_all.py ls_drive   Lok Sabha PDFs from the Roh15 Drive collection (default Houses 14 and 17: the mirror's gaps)
  python3 build/fetch_all.py rs         Rajya Sabha 1952-now, 'Floor' PDFs from sansad.in
"""
import ast, csv, gzip, json, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW = HERE / "raw"
UA = {"User-Agent": "Mozilla/5.0 (research client)"}
MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def fetch(url, timeout=240, tries=3):
    for k in range(tries):
        try:
            # the socket timeout covers each read only, so a trickling server could hold a worker for hours:
            # read in chunks and give up once the whole transfer passes the deadline
            end, buf = time.time() + timeout, bytearray()
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=min(timeout, 60)) as r:
                while chunk := r.read(1 << 16):
                    buf += chunk
                    if time.time() > end:
                        raise TimeoutError(f"transfer passed {timeout}s")
            return bytes(buf)
        except Exception as e:
            err = e
            time.sleep(5 * (k + 1))
    raise err


def save_text(dest, text):
    tmp = dest.with_name(dest.name + ".part")      # renamed only when complete, so a killed run leaves no half file
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        fh.write(text)
    tmp.rename(dest)


def pdf_to_text(data):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as tf:
        tf.write(data); tf.flush()
        return subprocess.run(["pdftotext", tf.name, "-"], capture_output=True, timeout=600).stdout.decode("utf-8", "ignore")


def log(name, *a):
    print(time.strftime("%H:%M:%S"), name, *a, flush=True)


def ls_ia(workers=6):
    docs = json.load(open(HERE / "ia_lok_sabha_debates_index.json"))["response"]["docs"]
    jobs = []
    for d in docs:
        m = re.search(r"\((\d{1,2})-([A-Za-z]{3})-(\d{4})\)", str(d.get("title")))
        date = f"{m.group(3)}-{MON[m.group(2)]:02d}-{int(m.group(1)):02d}" if m and m.group(2) in MON else "0000-00-00"
        jobs.append((date, d["identifier"]))

    def one(job):
        date, ident = job
        dest = RAW / "ls_ia" / f"{date}_{ident}.txt.gz"
        if dest.exists():
            return "have"
        try:
            names = [f["name"] for f in json.loads(fetch(f"https://archive.org/metadata/{ident}", 90)).get("files", [])]
            txt = next((n for n in names if n.endswith("_djvu.txt")), None)
            if not txt:
                return "no_text"
            save_text(dest, fetch(f"https://archive.org/download/{ident}/{urllib.parse.quote(txt)}").decode("utf-8", "ignore"))
            time.sleep(0.5)
            return "ok"
        except Exception as e:
            log("ls_ia", "FAILED", ident, repr(e)[:120])
            return "failed"

    tally = {}
    with ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(one, sorted(jobs))):
            tally[r] = tally.get(r, 0) + 1
            if i % 200 == 0:
                log("ls_ia", i, "of", len(jobs), tally)
    log("ls_ia", "DONE", tally)


def ls_drive(houses=(14, 17)):
    rows = [r for r in csv.DictReader(open(HERE / "drive_lok_sabha_pdfs_index.csv")) if int(r["lok_sabha"]) in houses]
    tally = {}
    for i, r in enumerate(rows):
        dest = RAW / "ls_drive" / f"ls{int(r['lok_sabha']):02d}_{r['file'].replace('.pdf', '')}.txt.gz"
        if dest.exists():
            res = "have"
        else:
            try:
                data = fetch(f"https://drive.google.com/uc?export=download&id={r['drive_file_id']}&confirm=t", 600)
                if data[:4] != b"%PDF":
                    log("ls_drive", "not a PDF (quota or confirm page), stopping at", r["file"], data[:80]); break
                save_text(dest, pdf_to_text(data)); res = "ok"
                time.sleep(2)
            except Exception as e:
                log("ls_drive", "FAILED", r["file"], repr(e)[:120]); res = "failed"
        tally[res] = tally.get(res, 0) + 1
        if i % 25 == 0:
            log("ls_drive", i, "of", len(rows), tally)
    log("ls_drive", "DONE", tally)


def rs(last_session=275, workers=2):
    idx = HERE / "rs_index.csv"
    if not idx.exists():
        out = []
        for s in range(1, last_session + 1):
            try:
                recs = json.loads(fetch(f"https://sansad.in/api_rs/debate/date-wise-debate?sessionNo={s}&locale=en&page=1&size=500", 90))
            except Exception as e:
                log("rs", "index FAILED session", s, repr(e)[:100]); continue
            for rec in recs:
                d, m, y = rec["date"].split("/")
                fd = rec["fileDetail"]
                files = ast.literal_eval(fd) if isinstance(fd, str) else fd
                for f in files:
                    out.append({"session": s, "date": f"{y}-{m}-{d}", "version": f.get("fileVersion"), "url": f.get("fileUrl")})
            time.sleep(0.5)
        with open(idx, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["session", "date", "version", "url"]); w.writeheader(); w.writerows(out)
        log("rs", "index written", len(out), "files")
    rows = [r for r in csv.DictReader(open(idx)) if r["version"] == "Floor" and r["url"]]

    def one(r):
        dest = RAW / "rs" / f"{r['date']}_s{int(r['session']):03d}.txt.gz"
        if dest.exists():
            return "have"
        try:
            data = fetch(urllib.parse.quote(r["url"], safe=":/"), 600)
            if data[:4] != b"%PDF":
                return "not_pdf"
            save_text(dest, pdf_to_text(data)); time.sleep(0.5)
            return "ok"
        except Exception as e:
            log("rs", "FAILED", r["date"], repr(e)[:120]); return "failed"

    tally = {}
    with ThreadPoolExecutor(workers) as ex:
        for i, res in enumerate(ex.map(one, rows)):
            tally[res] = tally.get(res, 0) + 1
            if i % 200 == 0:
                log("rs", i, "of", len(rows), tally)
    log("rs", "DONE", tally)


def ls_sansad(after="2018-08-10", workers=4):
    """Lok Sabha after the Internet Archive set ends: sansad.in lists sitting dates per Lok Sabha and session,
    and gives the verbatim debate PDF for each date (15th Lok Sabha on)."""
    idx = HERE / "ls_sansad_index.csv"
    if not idx.exists():
        lss = json.loads(fetch("https://sansad.in/api_ls/business/AllLoksabhaAndSessionDates?locale=en", 90))
        out = []
        for ls in lss:
            if ls["loksabha"] < 16:
                continue
            for ses in ls["sessions"]:
                for d in ses["dates"]:
                    dd, mm, yy = d.split("/")
                    if f"{yy}-{mm}-{dd}" > after:
                        out.append({"loksabha": ls["loksabha"], "session": ses["sessionNo"], "date": f"{yy}-{mm}-{dd}"})
        with open(idx, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["loksabha", "session", "date"]); w.writeheader(); w.writerows(out)
        log("ls_sansad", "index written", len(out), "dates")
    rows = list(csv.DictReader(open(idx)))
    (RAW / "ls_sansad").mkdir(exist_ok=True)

    def one(r):
        dest = RAW / "ls_sansad" / f"{r['date']}_ls{int(r['loksabha']):02d}_s{int(r['session']):02d}.txt.gz"
        if dest.exists():
            return "have"
        y, m, d = r["date"].split("-")
        try:
            meta = json.loads(fetch(f"https://sansad.in/api_ls/debate/text-of-debate?loksabha={r['loksabha']}&sessionNo={r['session']}"
                                    f"&debateDate={int(m)}/{int(d)}/{y}&locale=en", 90))
            url = (meta or {}).get("pdfUrl")
            if not url:
                return "no_pdf"
            data = fetch(url, 600)
            if data[:4] != b"%PDF":
                return "not_pdf"
            save_text(dest, pdf_to_text(data)); time.sleep(0.3)
            return "ok"
        except Exception as e:
            log("ls_sansad", "FAILED", r["date"], repr(e)[:120]); return "failed"

    tally = {}
    with ThreadPoolExecutor(workers) as ex:
        for i, res in enumerate(ex.map(one, rows)):
            tally[res] = tally.get(res, 0) + 1
            if i % 50 == 0:
                log("ls_sansad", i, "of", len(rows), tally)
    log("ls_sansad", "DONE", tally)


if __name__ == "__main__":
    if sys.argv[1] == "rs" and len(sys.argv) > 2:
        rs(workers=int(sys.argv[2]))
    else:
        {"ls_ia": ls_ia, "ls_drive": ls_drive, "rs": rs, "ls_sansad": ls_sansad}[sys.argv[1]]()
