# Ministers' speech quality: where things stand

*Research log, kept as the work happened (December 2026). Dates are when each step was done.*

## Purpose

Score how every Cabinet minister reasons on the floor of Parliament, 1952 to now, so the trend over time can be shown without cherry-picking. The rubric is in `RUBRIC_draft.md` and is approved.

This is one of several signals of a politician's quality (education, speech, achievements, criminal cases, controversies). The wider question is the lemons market in elections: what can voters actually learn about a candidate, and which signals are a facade? The education study found degree level flat but career depth falling (Preparation Index 75 in 1950 to 54 in 2026).

## Hypothesis to test, written down before the full run (3 December 2026)

**Claim under test:** ministers' speeches in older times were better than today's. A common impression, possibly nostalgia.

Ways it could look true without being true, and the control for each:
1. **Memory selects the great speeches.** Control: a random draw from the whole archive, never famous speeches.
2. **Old formal English reads as eloquence.** Control: years and names masked. On a subsample of about 200 turns, score a plain paraphrase as well as the original. If old turns lose more points when paraphrased, style is part of the gap.
3. **The scorer can tell the era anyway.** Control: on the same subsample, ask a separate agent to guess the decade. A high hit rate means blinding is weak.
4. **Mix of turn types and lengths changed.** Control: compare within type (reply, oral answer, exchange) and within length bands. Score the unscripted types as the main measure.
5. **Language shifted toward Hindi.** Control: compare by language within decade.
6. **The record changed.** Older debates may have been edited more before printing. Not controllable. Report it as a caveat.

What counts as a result: a fall in the decade means of the unscripted types that holds across items 2, 4 and 5. A fall in debate volume (counted by script, see below) is a separate finding: less debate is not worse reasoning.

Also measured by script, with no model: sitting days per year, words spoken by ministers per year, and the share of turns that are interruptions or uproar.

Linked to the education study: does a minister's speech score follow their career depth (T), their degree (A), or neither?

## Decisions already made

- **Rubric:** approved as written.
- **Models:** all model work ran as Claude subagents (Haiku, Sonnet, Opus) with the instruction sheets in this repo; no fine-tuning, no hidden prompts.
- **No cherry-picking:** per minister, per calendar year in office, a seeded random draw of up to 8 turns of 150+ words.
- **Trial before the full run:** 300 speeches first.

## Done

| Piece | State | Where |
|---|---|---|
| Source indexes | Done | `ia_lok_sabha_debates_index.json` (5,559 sittings), `rs_index.csv` (5,802 floor PDFs), `drive_lok_sabha_pdfs_index.csv` (6,371 PDFs) |
| Downloader | Working, resumable | `build/fetch_all.py` |
| Split a sitting into turns | Working | `build/split_speeches.py` |
| Match turns to ministers in office that day | Working | `build/match_ministers.py` |
| Trial sample | Drawn | `trial/sample.jsonl` (300 turns, 94 ministers, 80 sittings, all eight decades) |
| Trial pipeline | Run end to end through subagents | `build/trial_agents.py`, instruction sheets and batches in `trial/agents/`, results in `trial/final.jsonl` |

## Downloads (latest count)

| Source | Have | Of | Note |
|---|---|---|---|
| Lok Sabha, Internet Archive (1952–2018) | 4,002 | 5,559 | Still running |
| Rajya Sabha floor PDFs (1952–2025) | 504 | 5,802 | Still running, slow |
| Lok Sabha, Drive PDFs (14th and 17th Lok Sabha) | 109 | 445 | **Stopped.** See below |

To resume any of them: `python3 build/fetch_all.py ls_ia` (or `rs`, `ls_drive`). Files already on disk are skipped.

Projected size when complete: about 0.6 billion words, about 1.2 GB compressed.

## Known problems

1. **Drive download stops at file 110.** Google returns a "virus scan warning" page for large PDFs instead of the file. The download link needs the confirm token from that page. Not fixed yet.
2. **Drive PDFs have no dates in their names.** The date has to be read from the first page of each. Not built yet.
3. **Written answers are mixed in with speech.** Several sampled turns are written answers ("(a) No, Sir. (b) to (e) Do not arise"). The trial put the share at 165 of 300.
4. **Eight of the 80 trial sittings gave no minister turns.** Three are nearly empty files (Lok Sabha 1969-05-05 and 2016-11-18, Rajya Sabha 2020-02-01). Five are full-length Rajya Sabha sittings (1955-08-26, 1957-12-20, 1971-06-11, 2022-03-30, 2026-03-11) where the matcher found nothing; the recent two may be the garbled legacy-font Hindi. Not investigated. The list is in `trial/sitting_stats.json`.
5. ~~Lok Sabha after March 2021 has no reachable source.~~ Fixed: sansad.in has every sitting to 2026 (see below).
6. **Trial sample is thin in two decades:** 32 turns for the 1990s and 22 for the 2020s, against 41 elsewhere.

## Trial results (300 sampled turns, 80 sittings, all eight decades)

How it ran: 10 Haiku subagents labelled the turns and listed names and parties to mask; a script applied the masks (names, parties, years, dates); 10 Sonnet subagents scored, two independent passes with the turns shuffled differently in each; 1 Opus subagent settled disputes. About 2.7 million tokens in all (Haiku 1.6M, Sonnet 1.0M, Opus 0.05M). Scan errors were not rewritten by a model; the scorer was told to ignore them.

**What the labelling found**

- 165 of 300 sampled turns are not speech (written answers, tables, lists). Worst in the 2000s (29 of 41) and 2010s (34 of 41).
- 135 are speech: 56 replies, 36 oral answers, 27 exchanges, 16 prepared. 133 went to scoring (2 too damaged).
- Language: 280 English, 15 mixed, 5 Hindi. Hindi-speaking ministers are probably being missed by the matcher. Not checked.
- 27 of the 133 scored turns have other speakers' text run into them.

**What the scoring found**

- The two passes never differed by more than one point on any scale. Exact agreement 73% to 82% by scale. Both passes are the same model, so this shows consistency, not correctness.
- 4 turns were disputed, all on whether the turn could be scored at all. Opus ruled 3 scorable, 1 not. 130 turns have final scores.
- All four score levels are used on every scale.
- Masking: no years left visible; the minister's own surname still showed in 3 of 133 turns.
- Score rises with length (correlation 0.52). Replies of 300+ words average 2.15, shorter ones 1.50. The rubric says not to reward length, so this needs a look: long replies may simply have more room to show reasons and evidence, or the scorer may be rewarding length.
- By type: reply 1.94, prepared 1.75, exchange 1.42, oral answer 1.38.
- By decade the means run from 1.47 to 2.08 with 7 to 24 turns each. Too few to read as a trend.

**What must change before the full run**

1. ~~Filter written answers by script before sampling.~~ Done, see below.
2. ~~Find out why so little Hindi is matched.~~ Done, see below.
3. Tighten turn splitting, so other speakers' text does not run into the minister's.
4. Decide how to handle length: report scores within length bands, or change the rubric wording.
5. A person reads about 50 scored turns from `trial/final.jsonl`.

## Fixes after the trial (3 December 2026)

**Written-answer filter** (`not_speech()` in `build/split_speeches.py`; `match_sitting()` now marks every turn with `not_speech`).
A turn is marked as not speech if it opens with "(a)", "(a) and (b)", "(क)"; or lays papers or a statement on the Table; or is a formal amendment list; or sits under a "Written Answers" page header with no "Oral Answers" header nearby.
Checked against the 300 labelled trial turns: it catches 158 of the 165 non-speech turns. It also drops 7 turns labelled speech: 6 are "(a) ... a statement is laid on the Table" answers (scripted, so no loss) and 1 is a real oral answer. The 7 it misses are mostly turns where the splitter ran speakers together.
The splitter also now breaks at printed question numbers ("*538. Shri X: Will the Minister..."), so a question no longer runs into the answer before it.

**Hindi matching** (`build/match_ministers.py`). Three causes found and fixed:
1. The Devanagari-to-Latin letter table was misaligned, so ज read as "f" and ग as "r". "राजनाथ सिंह" became "rafnath" and matched nobody.
2. Recent Rajya Sabha PDFs use a legacy font that loses conjunct letters: श्री prints as "ी", श्रीमती as "ीमती", प्रकाश as "काश", मंत्री as "मंतर्ी". The splitter did not see these as speaker labels, so Hindi speeches were being credited to whoever spoke before (90 of them to "MR. CHAIRMAN" in the trial sittings). Both the splitter and the matcher now handle these forms.
3. A middle name missing from the roster blocked the match ("स्मृति ज़ुबिन ईरानी" against "Smriti Irani"). Names are now also compared one by one.

Two fixes to English matching found along the way: "Anto Antony" (a backbencher) was being taken for "A. K. Antony"; and names with doubled initials such as "T. T. Krishnamachari" could fail to match themselves. All 135 speech turns from the trial still match the same minister.

**Effect on the 80 trial sittings** (minister turns of 150+ words):

| Decade | All | Kept as speech | Of which Hindi |
|---|---|---|---|
| 1950s | 68 | 48 | 2 |
| 1960s | 157 | 83 | 8 |
| 1970s | 60 | 38 | 5 |
| 1980s | 123 | 61 | 1 |
| 1990s | 48 | 25 | 0 |
| 2000s | 248 | 72 | 5 |
| 2010s | 223 | 56 | 21 |
| 2020s | 54 | 45 | 21 |
| Total | 981 | 428 | 63 |

Still open on Hindi: the 1986-89 and 2004-09 Lok Sabha volumes are English translations, so they show no Hindi by design. Older scans garble Hindi names too badly to match ("श्री" read as "ओ" or "क्रो"). The legacy-font Hindi in Rajya Sabha text was tested (`trial/hindi_check/`): Sonnet read 12 minister turns from 2001 to 2026 and rated 8 fully readable, 4 mostly, none worse; figures and measures came through. What it could not recover: a Sanskrit verse, two court-case names, one word, and a bill title scrambled by page layout. The legacy font appears in 2001 and 2004 files as well as 2021 onward. So this text can go to scoring as it is, with the scorer told about the damage.

Eleven of the 80 sittings now give no Cabinet minister speech. The three checked are genuine: only junior ministers or backbenchers spoke at length.

## Full run, Lok Sabha 1952–2018 (done 4 December 2026)

**How it ran.** `build/full.py` split and matched all 5,537 dated Internet Archive sittings. It kept minister turns of 150+ words that the script did not flag as written answers. It drew up to 4 turns per minister per calendar year with a seeded key, giving 4,289 turns: 266 ministers, 1,172 minister-years (986 with a full draw of 4). Names, parties, years and dates were masked by script. Haiku labelled the turn type and scored all six scales in one pass (`full/SCORE_INSTRUCTIONS.md`), at about 85k tokens per batch of 25. All 4,289 are scored and 3,678 are scorable. Results: `full/score_out/`; analysis: `build/analyse.py` → `full/analysis_ls.txt`.

**Calibration before the run.** On the 130 trial turns, Haiku's per-turn means correlate 0.88 with Sonnet's. Each scale is within one point 97–100% of the time. Haiku is about 0.18 higher throughout. It labels turn type less reliably than Sonnet.

**Result (unscripted turns: replies, oral answers, exchanges; Haiku).**

| Decade | n | Mean | Answers | Reasons | Evidence | Engages | Specific | Command | Blames others | Heavily interrupted |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 1950s | 311 | 1.92 | 2.17 | 2.10 | 1.67 | 1.89 | 1.59 | 2.12 | 6% | 1% |
| 1960s | 478 | 1.79 | 2.08 | 1.94 | 1.60 | 1.71 | 1.49 | 1.95 | 7% | 6% |
| 1970s | 452 | 1.75 | 2.00 | 1.86 | 1.63 | 1.67 | 1.47 | 1.89 | 15% | 9% |
| 1980s | 506 | 1.81 | 1.99 | 1.91 | 1.76 | 1.63 | 1.58 | 2.00 | 17% | 7% |
| 1990s | 525 | 1.72 | 1.89 | 1.82 | 1.66 | 1.50 | 1.57 | 1.86 | 23% | 14% |
| 2000s | 421 | 1.84 | 1.97 | 1.83 | 1.91 | 1.56 | 1.75 | 2.03 | 19% | 10% |
| 2010s | 559 | 1.80 | 1.90 | 1.79 | 1.84 | 1.43 | 1.84 | 1.97 | 17% | 25% |

A regression of the turn mean on year, log length, type and language gives +0.010 per decade (se 0.005), i.e. no decline in the overall score. Length matters a lot (+0.38 per log-word). Hindi and mixed turns score 0.17 lower than English.

**Checks (210 unscripted turns, 30 per decade, `build/checks.py`, `full/check/`).**
- **Sonnet re-score.** Haiku is higher by 0.21–0.24 up to the 1990s and by 0.13–0.18 after. Sonnet's means: 1.70, 1.65, 1.52, 1.62, 1.46, 1.74, 1.80. That is no decline, with a trough in the 1970s–90s. Sonnet agrees on the shape by scale: reasons and engagement fall from the 1950s, evidence and specificity rise.
- **Guess the decade.** Haiku named the right decade for 79% of masked turns, and was within one decade for 97%. The clues were content: Five Year Plans, crores, Saka-date headers, topics. **The scorer cannot be blind to era.** Masking does not achieve it.
- **Plain paraphrase.** Re-scoring a plain modern-English rewrite changes the mean by −0.04 to +0.12 per decade, with no premium for old turns (1950s −0.04). Old formal style is not what earns the older turns their scores.

**Reading so far.** There is no overall decline in reasoning quality on the floor of the Lok Sabha. There is a change in kind:
- Early ministers answered the point, gave reasons and took on the other side more.
- Recent ministers cite more evidence and name concrete measures, but engage the other side less.
- Blaming others and heavy interruption rose sharply from the 1970s.
- The weakest decade is the 1990s, not the 2010s.

**Caveats.**
- Model scores only. No person has read a sample yet.
- Era is visible to the scorer.
- Hindi scores lower, possibly through scorer bias or OCR damage.
- Lok Sabha after 2018 is not covered.
- Rajya Sabha is scored to 1987 only (see below).
- The splitter still merges some speakers.

## Facade test: degree and career against speech (Lok Sabha, 4 December 2026)

`build/facade.py` → `full/minister_scores.csv`. Each minister's score is the mean residual of their unscripted turns, after adjusting for decade, log length, turn type and language. It covers 217 ministers with at least 4 such turns, all of them in the Preparation Index.

| Index part | r with adjusted speech score | 95% bootstrap interval |
|---|--:|---|
| Degree level (A) | +0.01 | −0.15 to +0.18 |
| Degree credibility (Q) | +0.12 | −0.05 to +0.30 |
| Career outside politics (T) | +0.18 | +0.05 to +0.30 |
| Index | +0.16 | +0.01 to +0.31 |

- Career depth tracks "gives reasons" (+0.25), "engages the other side" (+0.22) and "answers the point" (+0.22). It does not track evidence or specificity.
- Degree level tracks nothing. Graduates, postgraduates and doctorates sit within ±0.03 of each other.
- Ministers with a distinguished career score +0.10; those with no career outside politics score −0.03.
- Reading: the degree is a facade as a signal of how a minister reasons. Career depth is a weak real signal. Per-minister scores rest on about 15 turns each, so these correlations understate the true link.

## Rajya Sabha 1952–1987 (scored 4 December 2026)

The download runs oldest first. 1952–1987 were complete when matched. Draw: 1,798 rows, 1,790 distinct turns (8 repeats share a hash id), 116 ministers, 489 minister-years, 72 batches. Scored by a workflow of 18 Haiku agents (4 batches each); 3 turns the agents skipped were scored in `score_out/rs_sweep00.json`. 1,542 scorable. Every turn in this period is English. Output: `full/analysis_rs.txt`.

Unscripted means by decade, 1950s to 1980s: 2.00, 1.78, 1.81, 1.89 (Lok Sabha same decades: 1.92, 1.79, 1.75, 1.81). OLS slope −0.014 per decade (se 0.013), log-length +0.39. Same pattern as the Lok Sabha: a dip after the 1950s, no steady decline; the 1950s are a little higher in the Rajya Sabha. Blame rose 6% to 9–11%, interruption 3% to 9%. Exchanges fell hardest (1.81 to 1.36, with personal attacks 21% in the 1980s, n=24).

Facade test on both houses together (`facade.py ls_ia rs`, 224 ministers): degree A r=+0.05 [−0.10, +0.20]; Q +0.07; career T +0.19 [+0.07, +0.32]; index +0.18. Engages the other side vs T +0.27. Same conclusion as Lok Sabha alone. `full/minister_scores.csv` now holds both houses.

Fixes: `analyse.py` now reads sweep files too (it had missed the one Lok Sabha sweep turn, L01974; the Lok Sabha figures did not change at two decimals), and drops the language term when a house has no non-English turns.

Rajya Sabha ids are hashes of the turn, not positions. When later years arrive, run `match rs`, then `sample rs` (no `--upto`), then `batches rs`, and score only ids not already in `score_out`.

`full/cand_*.jsonl.gz` and `full/score_in/` are git-ignored. Regenerate them with `build/full.py match` and `build/full.py batches`.

## Lok Sabha December 2018 to 2026 (scored 4 December 2026)

Source: sansad.in. `https://sansad.in/api_ls/business/AllLoksabhaAndSessionDates` lists sitting dates for the 13th–18th Lok Sabha; `https://sansad.in/api_ls/debate/text-of-debate?loksabha=N&sessionNo=S&debateDate=M/D/YYYY&locale=en` returns the verbatim debate PDF for one date. `build/fetch_all.py ls_sansad` fetched 454 sittings (14 dates had no PDF) into `raw/ls_sansad/`; index in `ls_sansad_index.csv`. Ids are hashes with prefix N.

Draw: 584 turns, 41 ministers, 175 minister-years. Cabinet ministers give fewer long turns per sitting than in 2014–2018 (median 3 against 6); more answers come from Ministers of State, who are not in the roster. 61% of 2020s unscripted turns are Hindi, from PDFs whose font drops joined letters; `SCORE_INSTRUCTIONS.md` gained one sentence telling the scorer to read past this (Lok Sabha 1952–2018 and Rajya Sabha to 1987 were scored without it). One workflow agent wrote nothing for batches 8–11; they were re-run.

Results (`full/analysis_ls.txt`, run as `analyse.py ls_ia+ls_sansad`). Unscripted means: 2010s 1.77 (now including 2018–19), 2020s 1.63, the lowest decade. 2020s: engages the other side 1.18, gives reasons 1.49, blames others 37%, heavily interrupted 39%, personal attack 7%. Exchanges average 0.97 with 88% blaming. English-only 2020s: 1.74 (n=80), blame 30% (2010s English 9%). Hindi 2010s (clean text) 1.72 against Hindi 2020s (damaged font) 1.60: part of that gap may be the font.

Adjusted for log length, type and non-English, difference from the 2000s: mean 1950s −0.03 (se 0.04), 1990s −0.11 (0.03), 2020s −0.13 (0.04); engages 1950s +0.17, 2020s −0.26 (0.05); blame share 1950s −16 points, 2020s +12 (0.03). So no long decline, but the 2020s are a distinct low, driven by less engagement and more blame.

Facade test, all sources (`facade.py ls_ia ls_sansad rs`, 244 ministers): degree A r=+0.02 [−0.12, +0.16]; Q +0.08; career T +0.19 [+0.07, +0.31]; index +0.17.

Sonnet re-score of 60 random 2020s turns (`checks.py add202`, seed 20261205; 34 Hindi, 13 English, 13 mixed; files `check/sonnet_in/c202_b*.txt`, `check/sonnet_out/c202_b*.json`): Haiku 1.61, Sonnet 1.49, against Sonnet 1.74 for the 2000s set and 1.80 for the 2010s set. The Haiku–Sonnet gap (0.12) is the same as in recent decades, so the drop is not a Haiku artefact. Sonnet engages the other side 1.12 (2010s set 1.57). Sonnet also scores the Hindi turns low (1.34; English 1.76), so the damaged font does not explain the drop. Sonnet flags blame less often than Haiku (28% against 47% on this set; 9% against 18% on the earlier sets): the rise is there in both. Paraphrase and decade guess on the 2020s (`checks.py para202`, then `para202_assemble`): the next 60 turns in the same seeded order, not overlapping the Sonnet set (32 Hindi, 19 English, 9 mixed). Haiku rewrote each turn in plain English (Hindi translated from the damaged-font text), the rewrite was put back with its original context, and Haiku scored it. Original 1.63, paraphrase 1.59, change −0.04; Hindi turns −0.08, English +0.03; engages the other side 1.29 to 1.19. So the low Hindi scores are not the font: clean English versions score no higher. Decade guess (`check/GUESS_INSTRUCTIONS_2020.md`, the same sheet with 2020 added as an answer): 58 of 60 exact (97%), 2 guessed 2010s; clues are topics (Chandrayaan-3, Covid rations, Tokyo Olympics). The scorer knows these are recent, as it knows the era for every decade.

## Rajya Sabha 1988–2026 (scored 4 December 2026)

Download finished: 5,799 of 5,802 floor PDFs. Three (1961-12-04, 1992-03-13, 2015-05-02) fail on the server with a redirect loop. The fetcher was restarted with 8 workers, a whole-transfer deadline and atomic writes; it had been stuck on two stalled transfers with 2 workers.

`full.py match rs`, then `sample rs` (no `--upto`): 4,849 rows, 306 ministers, 1,375 minister-years. All 1,790 turns scored earlier were drawn again, so the staged draw held. `full.py batches rs --new` wrote only the 3,051 unscored turns as `score_in/rs_n_bNNNN.txt` (123 batches), so the scored `rs_bNNNN` files were not renumbered. A workflow of 31 Haiku agents scored them; 4 agents wrote nothing and 5 batches lost a turn, so 17 batches were re-run plus two sweep files (`rs_n_sweep00`, `rs_n_sweep01`). All 4,839 distinct turns are scored; 4,170 scorable.

Unscripted means by decade, 1950s to 2020s: 2.00, 1.78, 1.80, 1.85, 1.75, 1.81, 1.85, 1.69. 2020s: engages the other side 1.12 (2010s 1.48), blames others 30% (10%), heavily interrupted 26% (18%), personal attack 6% (0%). English-only 2020s: 1.81 against 1.92 in the 2010s; engages 1.30 against 1.57; blame 22% against 7%. Same pattern as the Lok Sabha: high in the 1950s, no steady decline after, a distinct low in the 2020s.

Facade test, every source (`facade.py ls_ia ls_sansad rs`, 288 ministers): degree A r=+0.02 [−0.10, +0.14]; Q +0.06; career T +0.13 [+0.02, +0.24]; index +0.12 [−0.00, +0.25]. Career tracks engages the other side +0.22, answers the point +0.17, gives reasons +0.15. Distinguished career +0.08, none −0.02. The career link is smaller than with the Lok Sabha alone (+0.19) but still clear of zero; degree level still shows nothing.

## Next steps, in order

1. Make the remaining three changes listed under the trial results (splitting, length, human read-through).
2. Fix the Drive download and date extraction.
3. When downloads finish, run matching over everything and report minister turns per year.
4. Decide speeches per minister-year (8 proposed) and run the full scoring.

## Still open

- Who does the 50-speech read-through.
- Whether to start the MP and MLA build (`../PLAN_all_levels_and_speech.md`, Part 1).
- The Preparation Index dashboard (`cabinet_education/build/dashboard/`) has not been tested in every browser.

## Blind check: era-scrubbed turns scored by Opus (2026-12-04)

Stand-in for human blind scoring, which needs people we don't have. `build/checks.py blind | blind_assemble | blind_report`; files in `full/check/blind/`.
- 35 unscripted Lok Sabha turns per decade (1950s, 2000s, 2010s, 2020s), seed 20261206, none from earlier check sets. Ids replaced by neutral codes (z000…) so the L/N source prefix can't date them.
- Haiku rewrote context and turn into neutral English with schemes, institutions, sums of money and dated terms removed (`SCRUB_INSTRUCTIONS.md`). One item (z007) came back with the turn merged into the context and was dropped: 139 turns.
- Decade guess on scrubbed text (Haiku): exact 59% (97% unscrubbed), within one decade 93%. Scrubbing helps but the check is only partly blind.
- Opus, scrubbed, unscripted: 1950s 1.82 · 2000s 1.62 · 2010s 1.56 · 2020s 1.49. 2020s vs 2000s −0.13 (se 0.12): same size as the main adjusted result, not significant at this n. Engages 1.94 · 1.50 · 1.40 · 1.21; blame 3% · 12% · 6% · 21%.
- 1950s vs 2000s +0.20 (se 0.13). Haiku (adjusted) and Sonnet had them level, so the "no golden age" reading is weaker than it looked: the 1950s may have been somewhat better; what the data does not show is a steady decline.

## Domain match: background vs ministry (2026-12-04)

`build/domain_match.py ls_ia ls_sansad rs` produces `full/domain_match.txt` and `.csv`.
- **Method:** each unscripted turn is tied to the cabinet stint held that day (PM stints dropped). Portfolios are mapped to 15 domains by keyword, and backgrounds by career field, career detail and degree field. Scores are adjusted residuals, as in facade.py. The bootstrap resamples ministers.
- **Coverage:** 6,894 turns, 308 ministers. Matched turns: 1,466 (career only) or 2,249 (broad).
- **Results:** small positive differences throughout, mostly not significant.
  - Overall: command of subject +0.04 [−0.01, +0.09].
  - Single-domain stints: answers the point +0.08 [+0.00, +0.17], engages +0.09 to +0.10.
  - Same minister, matched vs unmatched stint: command +0.07 (22 ministers).
  - Effect size ≈ 0.2–0.4 SD of minister-level scores.
- **Caveats:** turns are not tagged by ministry, so multi-portfolio stints dilute the match. The background coding is coarse.
- **Literature:** `LITERATURE_domain_expertise.md`. Jacqmin & Lefebvre 2016 and Jochimsen & Thomasius 2014 support sector experience; Pilny & Roesel 2020 finds doctor-ministers lowered hospital productivity. No Indian study of portfolio match was found.
- **Correction (2026-12-04):** the energy keyword `power` also matched "Empowerment". Fixed to `\bpower\b` in `domain_match.py`; rerun results are unchanged to two decimals. Hand-checked cabinet counts: Power/Energy/Petroleum/Coal 56 ministers (0 energy-sector careers, 14 lawyers, 19 politics-only, 4 with engineering or science education); Health 25 ministers, 3 physicians.

## Same-minister test: selection or environment? (5 December 2026)

`build/same_minister.py` → `full/same_minister.txt`. Unscripted turns from both houses (7,478 turns, 318 ministers), adjusted for log length, type, language and house, not for decade.

- 2010s to 2020s, all turns: overall 1.85 to 1.72 (−0.13); engages the other side 1.56 to 1.32; blames others 12% to 29%.
- The same ministers (19 with 3+ turns in each decade): overall −0.10 (95% interval −0.21 to −0.00; 15 of 19 fell); engages −0.20 (−0.37 to −0.05); blame +9 points (+1 to +18).
- New entrants in the 2020s score about the same as ministers who stayed (overall −0.02, engages −0.07) and blame less (23% against 33%).
- Those who left after 2014–2019 had scored a little higher than those who stayed (1.95 against 1.84), so part of the fall (roughly a third of the overall score) is who left.
- Comparison pair 2000s to 2010s: same ministers −0.04 overall (−0.12 to +0.04), engages −0.08, blame +2 points. So ministers drift down a little over a career anyway; the 2020s fall is about twice that drift. The intervals overlap for the overall score; the gap is clearer for engagement.
- Reading: the 2020s fall is mainly the same people answering worse, not worse people arriving. That is an environment or incentive effect, not a selection (lemons) effect. Only 19 ministers carry the paired result.
- The fixed-effect tables at the end of the output are not interpretable (period, cohort and career stage are collinear).
