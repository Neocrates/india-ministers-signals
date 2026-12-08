# Coding brief (round 2): beyond the degree — credential quality and pre-politics track record

We already coded each Cabinet minister's highest degree (`slices/coded_N.csv`). Degrees can be a facade, so we now code
the signals that make a credential more or less meaningful. These feed a transparent, multi-part index. Facts must be
rigorous: an honest `Unknown` beats a guess. Do **not** judge political skill, ideology or performance as a minister —
only education quality, credential integrity, and the person's professional/intellectual record **before or outside politics**.

## Input
- `slices/coded_N.csv` (round 1: degree, institutions, notes, sources) and `slices/evidence_N.jsonl`
- Cached article wikitext: `../raw/bios/<wiki_title>.wiki` (wiki_title is in evidence_N.jsonl). Use this first.
- Web search / fetch only where the cached article is silent or ambiguous (Lok Sabha / Rajya Sabha bios list "Profession";
  MyNeta affidavits list profession and education year). Be polite to servers; back off on 429.

## Output: `slices/index_N.csv` (UTF-8, Python csv module, one row per person_id, all people present)

```
person_id,name,institution_tier,distance_or_open,degree_timing,credential_integrity,career_field,career_level,career_years,scholarly_output,career_detail,source_url,confidence,notes
```

### institution_tier — where the highest (or most formative) degree was earned
- `T1` premier: globally elite universities (Oxford, Cambridge, LSE, Harvard, Yale, Columbia, Princeton, Stanford, MIT, Chicago,
  Wharton, Sorbonne, Edinburgh, other clear global top-50) **or** Indian premier institutions: IITs, IIMs, AIIMS, IISc,
  JNU, Delhi School of Economics, St Stephen's, Hindu College, SRCC, LSR, Miranda House, Presidency College (Calcutta / Madras),
  Elphinstone, St Xavier's (Bombay/Calcutta), Loyola (Madras), Madras Christian College, Fergusson, Government Law College Bombay,
  ILS Pune, NLSIU/NLUs, and — **only for degrees earned before 1960** — Allahabad University, Calcutta University, BHU, Aligarh Muslim
  University, Bombay University main colleges, which were then India's leading universities. Inns of Court count as T1 for law.
- `T2` regular: any other recognised university or college attended as a regular student.
- `T3` distance / open / correspondence / external only (IGNOU, DU School of Open Learning, YCMOU, Kota Open, external/private
  candidate), or institutions whose recognition is questioned.
- `None` (no tertiary education) | `Unknown`.

### distance_or_open: `Y` if the highest degree was earned by distance/correspondence/open/external mode; `N`; `Unknown`.

### degree_timing — when the highest degree was earned relative to the political career
- `Formative` earned before or at the start of adult working/political life (typically by ~age 27).
- `Late` earned after the person was already an MLA/MP/minister or after ~age 35 while in full-time politics
  (e.g. B.A./M.A./Ph.D. completed while a sitting legislator).
- `NA` (no degree) | `Unknown`.

### credential_integrity
- `Clean` no known issue.
- `Inconsistent` declarations differ across affidavits/bios (e.g. different degrees in different years).
- `Disputed` a public, documented controversy over authenticity that is unresolved.
- `False` a claim found false by a court/tribunal/university/official inquiry, or a degree from a fake/unrecognised
  university claimed as real.
Record the specifics in notes with a source.

### career_field — main occupation **before entering full-time politics** (or held in parallel at a professional level)
One of: `Politics/Activism only` (student politics → party work; freedom struggle without another profession) |
`Law practice` | `Judiciary` | `Academia/Research` | `Civil service/Diplomacy` | `Military/Police` | `Medicine` |
`Engineering/Technical` | `Economics/Finance professional` (economist, banker, CA, finance professional) |
`Business/Industry` | `Journalism/Writing` | `Agriculture/Farming` | `Arts/Film/Sports` | `Social work/NGO` | `Teaching (school)` |
`Royalty/Landed` | `Trade union/Labour` | `Other` | `Unknown`.

### career_level — depth of that professional record (not of the political career)
- `None` no meaningful profession outside politics (or only nominal: "agriculturist", "social worker" with no record).
- `Modest` practised for a few years / at a local level (district-court lawyer, small business, school teacher, junior officer).
- `Substantial` sustained professional career with responsibility (High Court practice, college lecturer/professor,
  mid/senior civil servant or officer, practising doctor/engineer for years, established business, editor).
- `Distinguished` nationally/internationally recognised expertise: senior advocate with landmark practice, Supreme/High Court
  judge, professor of standing, RBI/Planning Commission/World Bank-level economist, secretary-level civil servant or ambassador,
  general officer, eminent scientist/doctor, major industrialist-technocrat, renowned author/journalist.
Freedom-movement leaders with no other profession: `Politics/Activism only`, `None`, regardless of stature — the index
deliberately separates political stature from professional formation (note it in career_detail).

### career_years: approximate years in that profession before full-time politics (integer) or blank if Unknown.

### scholarly_output
- `Substantial` authored serious non-memoir books, research papers, or policy works (e.g. economists, jurists, historians).
- `Some` a few substantive books/articles.
- `None` none known (memoirs, speech collections, poetry anthologies alone → `None` unless widely recognised literary work → `Some`).

### confidence: `High` (bio/affidavit/official or a detailed well-sourced article) | `Medium` | `Low`.

Spend effort on people where the cached article is thin. When done, reply with counts by career_level, institution_tier,
credential_integrity, and a short list of the judgement calls a reviewer should look at.
