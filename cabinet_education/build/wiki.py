"""Polite, cached Wikipedia fetcher (wikitext + plain extracts) with retry/backoff."""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path

API = "https://en.wikipedia.org/w/api.php"
UA = "NeocratesResearch/0.1 (academic research on Indian cabinet education)"


def _get(params, tries=6):
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2})
    delay = 2.0
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # 429 / transient
            print(f"  retry {params.get('page') or params.get('titles')}: {e}", file=sys.stderr)
            time.sleep(delay)
            delay *= 2
    raise RuntimeError(f"failed: {params}")


def wikitext(page, cache_dir):
    f = Path(cache_dir) / (page.replace("/", "_") + ".wiki")
    if f.exists() and f.stat().st_size > 0:
        return f.read_text()
    d = _get({"action": "parse", "page": page, "prop": "wikitext", "redirects": 1})
    txt = d.get("parse", {}).get("wikitext", "")
    title = d.get("parse", {}).get("title", page)
    if txt:
        f.write_text(txt)
        (Path(cache_dir) / (page.replace("/", "_") + ".title")).write_text(title)
    time.sleep(1.0)
    return txt


def extract(title, cache_dir):
    f = Path(cache_dir) / (title.replace("/", "_") + ".txt")
    if f.exists() and f.stat().st_size > 0:
        return f.read_text()
    d = _get({"action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": title})
    pages = d.get("query", {}).get("pages", [])
    txt = pages[0].get("extract", "") if pages else ""
    f.write_text(txt or "NOEXTRACT")
    time.sleep(1.0)
    return txt


if __name__ == "__main__":
    mode, cache = sys.argv[1], sys.argv[2]
    Path(cache).mkdir(parents=True, exist_ok=True)
    for p in sys.argv[3:]:
        t = wikitext(p, cache) if mode == "wikitext" else extract(p, cache)
        print(p, len(t))
