# How educated have India's Union Cabinet ministers been, 1947–2026?

*Research note · compiled 2 December 2026 · dataset in `data/`, method in `build/`*

**Scope:** Every person who held **Cabinet rank** in the Union government (including the PM and Deputy PM) from 15 Aug 1947 to 2 Dec 2026.
That is 28 governments, from the first Nehru ministry to Modi III, covering **382 people** and **697 person-government rows**.
Ministers of State and Deputy Ministers are excluded.
The measure is each person's **highest earned qualification**. Honorary degrees are not counted.

## Headline findings

1. **There is no long-run rise in the share of graduates.** Graduates or above have been 80–90% of every Cabinet since 1947.
   The Nehru-era entrants (89% graduate+ across 1947–64) were about as well credentialed as today's.
   The figure has moved within a band rather than trending up.
2. **What changed is the gap with Parliament.** In 1952 the Cabinet (≈85% graduate+) was far more educated than the Lok Sabha (58%).
   By 1989 the Lok Sabha had caught up to ≈78%, where it has stayed. The Cabinet no longer stands out against the House it is drawn from.
3. **Postgraduate degrees became more common, with a peak under Manmohan Singh.** Postgraduate-or-above holders were about 30% of Cabinet ministers until the late 1980s.
   The share was 45–50% in the coalition years and Manmohan II (52%). It fell to 27% in Modi I and is back to 42–45% in Modi II and III.
4. **The lawyer-politician has faded.** People with a law degree were 40–60% of every Cabinet until 1991, peaking at 64% in Rajiv I.
   They are about 20% today (Modi II 22%, Modi III 19%).
   Barristers trained at London's Inns of Court were 17% of Nehru-era entrants; none has been a Cabinet minister since the 1980s.
   Degrees now spread across humanities, economics, commerce, science and engineering.
5. **Foreign degrees went from common, to rare, to common, and back to rare.** About 25–30% of ministers held foreign degrees under Nehru and Indira (1947–77).
   That fell to almost zero from 1977 to the 1990s, rose to 20–22% under Manmohan Singh, and has been 0–10% under Modi.
6. **There have always been ministers without a degree, but their profile changed.** Before 1977 they were mostly freedom-movement figures who left college (Mahavir Tyagi, S. K. Patil) or had traditional learning (Maulana Azad).
   After 1977 they were mass-politics leaders (Devi Lal, Zail Singh, Bhajan Lal, George Fernandes).
   Since 2004 sworn affidavits have shown several who are better known as graduates (Amit Shah, Smriti Irani, Sharad Pawar).
   Of those who first entered the Cabinet under Modi, 18% have no degree. That matches 1977–2004 (17–18%) and is above the 10–11% of the other eras.

## Beyond the degree: the Preparation Index

A degree says little on its own. The index describes what a minister brought to office from **outside politics**. It does not measure how good a minister anyone was.
(It was first drafted as the "Education & Competence Index". The name was dropped because competence in office is not what it measures.)

Three parts, each scored 0–100 for each minister:

- **A, Degree level:** the highest qualification actually earned. Below class 10 = 0, class 10 = 25, class 12 = 40, college without a degree = 55, graduate = 75, postgraduate = 90, doctorate = 100.
- **Q, Degree credibility:** how far that degree can be relied on as evidence of study. Scored only for people who hold a degree.
  Premier institution 100, other recognised college 60, distance or open university 25.
  Minus 20 for a degree taken late while already in office, minus 20 if sworn declarations disagree, minus 40 if authenticity is publicly disputed. A claim found false scores 0.
- **T, Career:** the depth of a profession before or outside politics. None 0, modest 35, substantial 70, distinguished 100, plus 7 or 15 for serious scholarly writing (capped at 100).

**Index = 0.35 A + 0.25 Q + 0.40 T.** A minister with no degree has no Q, so their index uses A and T with those weights scaled up to total 1.
A Cabinet's score is the plain average of its ministers.

**Gap = A − T.** It measures how far the degree runs ahead of anything done with it outside politics.
The plainer form of the same thing needs no scores: the share of ministers who hold a degree and have **no profession outside politics** ("degree only").

The weights and two contested rules are judgements, so the dashboard lets a reader change them and recalculates everything: `build/dashboard/index.html`.
The rubric is in `build/INDEX_BRIEF.md`, the scoring in `build/index.py`, and the person-level scores in `data/people_index.csv`.

**Finding: degree level stayed flat while the career behind it fell.**

| Cabinet on 1 July | Index | Degree level | Credibility | Career | Gap (A − T) | Degree only | No profession outside politics |
|---|--:|--:|--:|--:|--:|--:|--:|
| 1950 | 75 | 70 | 100 | 70 | 1 | 13% | 12% |
| 1970 | 64 | 83 | 84 | 36 | 46 | 40% | 25% |
| 1990 | 58 | 76 | 69 | 38 | 38 | 28% | 28% |
| 2010 | 59 | 83 | 70 | 32 | 51 | 46% | 46% |
| 2026 | 54 | 78 | 64 | 30 | 47 | 42% | 42% |

- In 1950 about one minister in eight held a degree with no profession behind it. In 2026 it is about two in five.
- Nehru's first Cabinet was full of people with a real career before politics: jurists, economists, academics and administrators (Ambedkar, John Matthai, C. D. Deshmukh, Shanmukham Chetty).
- Flagged credentials (disagreeing affidavits, disputed or false claims) are a post-1990s phenomenon. This is partly because affidavits only began in 2003, so earlier inconsistencies could not be seen.

**Two rules are contested. Neither changes the direction of the result.**

| Cabinet on 1 July | Index as published | Old universities rated as regular colleges | Politics counted as a modest career |
|---|--:|--:|--:|
| 1950 | 75 | 73 | 77 |
| 1970 | 64 | 62 | 68 |
| 1990 | 58 | 56 | 62 |
| 2010 | 59 | 59 | 65 |
| 2026 | 54 | 54 | 60 |

- **The pre-1960 rule.** The rubric rates Allahabad, Calcutta, Banaras, Aligarh and Bombay as premier for degrees earned before 1960, because they were then the country's leading universities.
  36 of the 117 premier ratings rest only on this rule, and no later graduate can get one. So the rule builds part of the fall in credibility into the score.
  Without it, credibility falls from 89 to 64, not from 100 to 64. About a third of the published fall is the rule.
- **Politics as zero.** A life in politics or the freedom movement scores 0 on career by design, because the index is about life outside politics.
  Scoring it as a modest career (35) lifts every era by 2–6 points and leaves the decline in place (77 to 60).

**The result is not an artefact of the weights.** Each person is counted once, in the era they first reached Cabinet rank (`data/index_sensitivity.csv`).
Under every weighting, the 1947–64 entrants score highest and the 2014–26 entrants lowest:

| Era of first entry | People | Baseline 35/25/40 | Equal | Degree-heavy 50/30/20 | Career-heavy 20/20/60 |
|---|--:|--:|--:|--:|--:|
| 1947–64 | 49 | 75 | 77 | 78 | 72 |
| 1964–77 | 43 | 65 | 66 | 71 | 58 |
| 1977–91 | 92 | 57 | 59 | 65 | 49 |
| 1991–2004 | 81 | 55 | 56 | 61 | 48 |
| 2004–14 | 61 | 59 | 60 | 67 | 51 |
| 2014–26 | 56 | 52 | 54 | 61 | 43 |

**What the gap could mean.** These are consequences that research on political selection points to. This dataset shows the gap; it does not test them.

- The degree stops telling voters anything. Four in five ministers have always had one, so it cannot tell them apart (the logic of Spence, "Job Market Signaling", *Quarterly Journal of Economics*, 1973).
- Rules that screen on degrees screen on the weaker signal. Studies that looked for a payoff from leaders' degrees mostly did not find one:
  Carnes and Lupu, "What Good Is a College Degree?", *Journal of Politics*, 2016 (several countries);
  Lahoti and Sahoo, "Are educated leaders good for education? Evidence from India", *JEBO*, 2020 (graduate MLAs improved schooling outcomes only in already better-off states).
- A minister with no career to return to depends on the party for a livelihood (Weber's "living off politics", 1919), under an anti-defection law that already lets parties unseat dissenters.
- Less first-hand professional expertise sits at the Cabinet table.

**What the index does not measure:** political skill, administrative ability in office, or probity.
The rise in "degree only" also reflects wider access: politics opened to people who never had a route into the old professions.

**Coding notes and judgement calls:** these are in `build/INDEX_NOTES.md`.
22 people have no index score because their degree or career is unknown.
About 1 in 10 career codings is Low confidence; a few (e.g. Javadekar, Pralhad Joshi) rest on general knowledge with no cited page.

## By era of first entry (each person counted once, in the era they first reached Cabinet rank)

| Era | People | Graduate+ | Postgrad+ | Doctorate | Below graduate | Law degree | Bar-at-law | Foreign degree |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| 1947–64 Nehru | 49 | 89% | 32% | 11% | 11% | 40% | 17% | 30% |
| 1964–77 Shastri, Indira | 43 | 89% | 37% | 16% | 11% | 45% | 16% | 26% |
| 1977–91 Janata → Chandra Shekhar | 92 | 83% | 37% | 6% | 17% | 51% | 0% | 4% |
| 1991–2004 Rao → Vajpayee | 81 | 82% | 39% | 10% | 18% | 35% | 1% | 8% |
| 2004–14 Manmohan Singh | 61 | 90% | 44% | 7% | 10% | 38% | 0% | 18% |
| 2014–26 Modi | 56 | 82% | 36% | 9% | 18% | 20% | 0% | 5% |

Percentages exclude people whose qualification is Unknown (17 people in total; none after 1996).

**Benchmark: the Lok Sabha.** These figures are from the Election Commission / PIB, *General Election 2024* reference handbook, pp. 114–115.

| Lok Sabha | 1st 1952 | 4th 1967 | 7th 1980 | 9th 1989 | 13th 1999 | 15th 2009 | 17th 2019 |
|---|--:|--:|--:|--:|--:|--:|--:|
| Graduate+ | 58% | 66% | 68% | 78% | 80% | 78% | 77% |

## By government

| Government | Ministers | Graduate+ | Postgrad+ | Doctorate | Law degree | Foreign degree | Unknown | High-confidence |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Nehru (1947-52) | 23 | 81% | 29% | 14% | 43% | 33% | 2 | 30% |
| Nehru I (1952-57) | 21 | 86% | 29% | 5% | 33% | 24% | 0 | 48% |
| Nehru II (1957-62) | 15 | 87% | 27% | 0% | 40% | 20% | 0 | 47% |
| Nehru III (1962-64) | 24 | 92% | 29% | 8% | 33% | 25% | 0 | 62% |
| Nanda acting (1964) | 13 | 92% | 31% | 0% | 46% | 23% | 0 | 69% |
| Shastri (1964-66) | 18 | 78% | 33% | 6% | 39% | 28% | 0 | 67% |
| Nanda acting (1966) | 14 | 71% | 36% | 0% | 50% | 29% | 0 | 71% |
| Indira I (1966-67) | 16 | 80% | 27% | 0% | 53% | 20% | 1 | 75% |
| Indira II (1967-71) | 24 | 91% | 35% | 17% | 35% | 26% | 1 | 71% |
| Indira III (1971-77) | 32 | 96% | 32% | 11% | 57% | 21% | 4 | 50% |
| Desai (1977-79) | 22 | 85% | 25% | 5% | 40% | 5% | 2 | 46% |
| Charan Singh (1979-80) | 21 | 88% | 31% | 6% | 50% | 0% | 5 | 33% |
| Indira IV (1980-84) | 25 | 88% | 25% | 4% | 58% | 0% | 1 | 56% |
| Rajiv I (1984) | 14 | 86% | 14% | 7% | 64% | 0% | 0 | 64% |
| Rajiv II (1984-89) | 32 | 84% | 32% | 3% | 55% | 3% | 1 | 66% |
| V.P. Singh (1989-90) | 18 | 83% | 56% | 6% | 50% | 6% | 0 | 44% |
| Chandra Shekhar (1990-91) | 15 | 86% | 36% | 14% | 21% | 14% | 1 | 67% |
| Narasimha Rao (1991-96) | 28 | 81% | 27% | 12% | 35% | 12% | 2 | 57% |
| Vajpayee I (1996) | 12 | 100% | 50% | 8% | 42% | 0% | 0 | 92% |
| Deve Gowda (1996-97) | 21 | 86% | 43% | 5% | 43% | 10% | 0 | 71% |
| Gujral (1997-98) | 20 | 90% | 50% | 5% | 45% | 10% | 0 | 70% |
| Vajpayee II (1998-99) | 25 | 96% | 48% | 16% | 44% | 0% | 0 | 92% |
| Vajpayee III (1999-2004) | 47 | 85% | 43% | 11% | 36% | 6% | 0 | 92% |
| Manmohan I (2004-09) | 39 | 92% | 44% | 5% | 41% | 20% | 0 | 90% |
| Manmohan II (2009-14) | 54 | 89% | 52% | 7% | 41% | 22% | 0 | 91% |
| Modi I (2014-19) | 33 | 79% | 27% | 3% | 39% | 0% | 0 | 91% |
| Modi II (2019-24) | 40 | 85% | 42% | 10% | 22% | 5% | 0 | 92% |
| Modi III (2024-) | 31 | 84% | 45% | 10% | 19% | 10% | 0 | 97% |

"Ministers" counts everyone who held Cabinet rank at any point in that government, so governments with many reshuffles (Vajpayee III, Manmohan II) look large.
For a single-day view, `data/yearly_snapshot.csv` shows the Cabinet as it stood on 1 July of each year from 1948 to 2026.
Small governments (Nanda, Vajpayee I, Rajiv I) move by 7–8 points when one person changes category, so read them as part of their era.

## Caveats that matter for interpretation

- **The sources change over time, and this biases the comparison.** From 2004 the main source is the **sworn election affidavit** (MyNeta/ECI).
  Before that it is Lok Sabha / Rajya Sabha member bios and biographies.
  Affidavits are stricter. They coded several ministers lower than their popular biographies would: Amit Shah (2nd-year B.Sc.), Sharad Pawar (affidavit: 10th pass; bio: B.Com.), Arjun Munda, Chirag Paswan, Nitin Gadkari (B.Com. LL.B., not M.Com.).
  Earlier ministers never had to swear to their degrees. The modern "below graduate" share is therefore likely **overstated relative to earlier eras**, not understated.
- **Traditional and non-university learning fits poorly on a degree scale.**
  Maulana Azad (classical Islamic scholarship, no university degree) is coded below graduate.
  Lal Bahadur Shastri's Kashi Vidyapith "Shastri" is counted as a degree.
  Bar-at-law without a university degree (Vallabhbhai Patel) is counted as Graduate.
- **Oxford/Cambridge M.A.s are not counted as postgraduate.** They are awarded on seniority, not by examination (Mani Shankar Aiyar, M. C. Chagla).
  Polytechnic diplomas after matriculation are coded Higher secondary (H. D. Deve Gowda, Jual Oram, G. Kishan Reddy).
- **Some degrees were earned after the person's Cabinet service.** Examples are Mansukh Mandaviya's B.A., M.A. and Ph.D. (2014–21) and Manohar Joshi's Ph.D. (2011).
  The dataset codes each person's highest qualification, not their qualification at the time of each stint; the cases are noted in `notes`.
- **Disputed claims are recorded, not adjudicated.** Narendra Modi's M.A. authenticity, Smriti Irani's declarations, and Ghani Khan Choudhury's false barrister claim are coded on the best available source and flagged in `notes`.
- **Confidence improves over time.** About 90% of rows are High confidence from 1996 onward, against about 30–70% for 1947–91.
  31 people are Low confidence and 17 are Unknown; every one of them served only in governments formed before 1996.
  Those 1947–91 figures carry roughly ±5 points of uncertainty.
- **The roster before 1990 rests on Wikipedia's ministry pages,** filtered to drop Ministers of State.
  From 1990 to 2021 it was checked against TCPD's Indian Council of Ministers dataset (Cabinet Secretariat-based); see `build/ROSTER_NOTES.md`.

## Files

| File | What it is |
|---|---|
| `data/ministers_by_government.csv` | **Main dataset.** One row per person per government: dates at Cabinet rank, portfolios, party, education coding, source, confidence |
| `data/people_education.csv` | One row per person: education coding, institutions, best source URL and type, notes |
| `data/government_summary.csv` | The by-government table above, with level counts and field mix |
| `data/yearly_snapshot.csv` | The Cabinet's education profile on 1 July each year, 1948–2026 |
| `data/people_index.csv` | One row per person: the codings behind the index and the baseline scores |
| `data/stints.csv` | Who held Cabinet rank in which government, with dates. The dashboard recalculates from this and `people_index.csv` |
| `build/dashboard/` | The dashboard's page and script (`index.html`, `app.js`); `old_index_v1.html` is the first version |
| `build/` | Scripts (`roster.py` → `evidence.py` → coding → `merge.py`), coding rules (`CODING_BRIEF.md`), roster decisions |
| `raw/` | Cached Wikipedia ministry and bio pages, TCPD dataset |

## Sources

- Roster: English Wikipedia ministry articles (First Nehru ministry … Third Modi ministry), retrieved 2 Dec 2026.
  Cross-checked with Agrawal et al. (2021), *TCPD-ICoM: Indian Council of Ministers Dataset 1.1*, Trivedi Centre for Political Data, Ashoka University.
- Education, by source type:
  - Election affidavits via MyNeta/ADR: 120 people.
  - Lok Sabha / Rajya Sabha member bios (sansad.in; *Rajya Sabha Members Biographical Sketches 1952–2019*): 141.
  - Official profiles: 6.
  - Wikipedia: 91.
  - News and other: 25.
  - Per-person URLs are in `source_url`.
- Benchmark: Election Commission of India / PIB, *General Election 2024* reference handbook, "Educational Background of Members from 1st to 17th Lok Sabha", pp. 114–115.
  PRS Legislative Research, *Vital Stats: 70 years of Parliament* (May 2022).

## Open items

- Resolve the 17 Unknowns (e.g. C. H. Bhabha, K. C. Neogy, Sitaram Kesri, Uma Shankar Dikshit, Brahm Prakash).
  The best lead is the Lok Sabha Secretariat's *Who's Who* volumes and the archived 1st–12th Lok Sabha bios, which some researchers could not reach.
- Check two TCPD-only Cabinet entries, S. B. Nyamagouda (1991–93) and Som Pal (1998–99), against Cabinet Secretariat notifications.
- Optionally add the Interim Government (Sept 1946 – Aug 1947) as a pre-independence reference point.
