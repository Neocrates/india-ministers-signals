# Coding brief: education of Indian Union Cabinet ministers (1947–2026)

Goal: for every person in your slice, record their **highest earned educational qualification**, with a source.
This feeds a study of how Cabinet ministers' education changed government by government since independence.
Facts must be rigorous: a wrong "Graduate" is worse than an honest "Unknown".

## Input
`slices/evidence_N.jsonl` — one JSON per person: `person_id`, `wiki_title` (English Wikipedia article title),
`governments` they sat in at Cabinet rank, `infobox` (education fields from the article), `sentences`
(education-bearing sentences from the article; some are noise — ignore anything not about this person's own schooling).
Full cached article wikitext is at `../raw/bios/<wiki_title>.wiki` if you need more context.

## Output
Write `slices/coded_N.csv` (UTF-8, header exactly as below, one row per person_id in your slice, every person present):

```
person_id,name,highest_level,qualification_detail,primary_field,law_degree,bar_at_law,foreign_educated,institutions,source_url,source_type,confidence,notes
```

- `name`: common name.
- `highest_level` (exactly one of):
  `Below secondary` | `Secondary` (matric / 10th / high school) | `Higher secondary` (intermediate / 12th / PUC) |
  `Undergraduate (incomplete)` | `Graduate` | `Postgraduate` | `Doctorate` | `Unknown`
  - LLB, MBBS, BE/BTech, CA, BEd count as **Graduate** unless a higher earned degree exists.
  - MA, MSc, MCom, MBA, LLM, MD/MS (medicine), MPhil, PG diploma count as **Postgraduate**.
  - **Bar-at-law** (Inns of Court) counts as **Graduate** on its own (many were called to the Bar without a university
    degree); set `bar_at_law=Y`. If they also hold an MA etc., use the higher level.
  - PhD / DPhil / DLitt / DSc **earned** = Doctorate. **Honorary degrees never count.**
  - Studied at a college but no degree completed = `Undergraduate (incomplete)`.
  - Military commission with no degree: level by actual schooling; field `Military`.
- `qualification_detail`: short human text, e.g. "B.A. (Allahabad), LL.B." / "Matriculation" / "M.A. Economics, LL.B.".
- `primary_field` (field of the highest/main degree): `Law` | `Arts/Humanities` | `Social sciences/Economics` |
  `Science` | `Engineering/Technology` | `Medicine` | `Commerce/Business` | `Agriculture` | `Military` | `Other` | `Unknown`.
  For "B.A., LL.B." pick `Law` if they practised law, else note both in detail and pick Law (it's the professional degree).
- `law_degree`, `bar_at_law`, `foreign_educated` (any degree/qualification earned outside India): `Y` / `N` / `Unknown`.
- `institutions`: semicolon-separated, main ones.
- `source_url`: the single best source actually supporting the coding (not just a homepage).
- `source_type`: `affidavit` (MyNeta/ECI) | `parliament_bio` (Lok Sabha / Rajya Sabha / sansad.in member profile) |
  `official` (PIB, ministry, govt site) | `wikipedia` | `news` | `book` | `other`.
- `confidence`: `High` = affidavit / parliament bio / official, or Wikipedia with a clear specific statement corroborated by
  a second source; `Medium` = clear Wikipedia statement only, or reputable news; `Low` = vague / inferred / single weak source.
- `notes`: conflicts between sources (e.g. affidavit says X, Wikipedia says Y), disputed claims (e.g. degree controversies),
  degree earned only after the Cabinet stint, anything a reviewer should know. Keep short.

## Method
1. Code first from the evidence. Infobox "education"/"alma_mater" listing a college does NOT prove graduation —
   look for an explicit degree.
2. For everyone with no evidence, vague evidence, or anyone who was a Lok Sabha / Rajya Sabha member after 2004,
   check a primary source:
   - MyNeta affidavits (myneta.info — search by name; affidavits from 2004 onward have an "Education" field) — best for 2004+.
   - Lok Sabha / Rajya Sabha member bio pages (sansad.in, loksabha archives, rajyasabha.nic.in) — have "Educational
     Qualifications". Archived copies via web.archive.org are fine.
   - For 1947–1980s figures, standard biographies / Lok Sabha "Who's Who" / reputable profiles.
   Be polite to servers: no bursts of parallel requests; on HTTP 429 back off.
3. Where affidavit and Wikipedia disagree, prefer the **sworn affidavit** for the level and say so in notes.
4. If you truly cannot establish it, write `Unknown` with confidence `Low` and say what you tried in notes.
   Do not guess.

Spend effort where it matters: people with no/ambiguous evidence first. Don't burn time re-verifying obvious,
well-documented cases (e.g. "PhD from Cambridge" for an economist with a detailed bio).

When done, reply with: count by highest_level, count by confidence, and a list of the person_ids you left Unknown or Low.
