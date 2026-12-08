"""Cross-check Wikipedia-derived cabinet roster against TCPD-ICoM (Cabinet Secretariat-based), 1990-2021."""
import csv, re, sys, unicodedata
from collections import defaultdict
sys.path.insert(0, '.')
from roster import GOVS

def norm(n):
    n = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode().upper()
    n = re.sub(r'\(.*?\)|\{\{.*?\}\}', ' ', n)
    n = re.sub(r'\b(SHRI|SMT|DR|PROF|KUMARI|SARDAR|CHAUDHARY|CH)\b\.?', ' ', n)
    toks = re.findall(r'[A-Z]+', n)
    return toks

def key(n):
    t = norm(n)
    return (t[-1], t[0][0]) if t else ('', '')

tc = list(csv.DictReader(open('../raw/TCPD_Indian_Cabinet_1990_2021.csv', encoding='utf-8-sig')))
people = {r['person_id']: r for r in csv.DictReader(open('people.csv'))} if False else None
roster = list(csv.DictReader(open('roster_raw.csv')))
wk = defaultdict(set)
by = defaultdict(list)
for r in roster: by[(r['government'], r['wiki_title'])].append(r)
for (g, t), v in by.items():
    if any(x['junior_flag'] != 'Y' for x in v): wk[g].add((key(t), t))

for page, gov, pm, gs, ge in GOVS:
    if gs < '1990-01-01' or gs > '2021-12-31': continue
    ge2 = ge or '2099-01-01'
    tset = {}
    for r in tc:
        if r['rank'] in ('CM', 'PM', 'DPM') and r['appointment_begin'] < ge2 and (r['appointment_end'] or '2099') > gs:
            # overlap of at least 1 day strictly inside the govt
            tset[key(r['name'])] = r['name']
    wset = {k: t for k, t in wk[gov]}
    only_w = sorted(t for k, t in wset.items() if k not in tset)
    only_t = sorted(n for k, n in tset.items() if k not in wset)
    print(f"\n{gov}: wiki={len(wset)} tcpd={len(tset)}")
    if only_w: print("  wiki-only:", only_w)
    if only_t: print("  tcpd-only:", only_t)
