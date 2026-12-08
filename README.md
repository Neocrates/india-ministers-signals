# What can voters learn about a minister?

Open data and code for two studies of India's Union Cabinet ministers, 1947–2026:

1. **`cabinet_education/`**: the education and career of all 382 people who held Cabinet rank, and a *Preparation Index* built from them.
2. **`parliament_speech/`**: how those ministers reason when they answer in Parliament. 9,712 randomly drawn answers from both Houses (1952–2026) were marked on six 0–3 scales.

The question behind both: voters can't see how capable a politician is, so they fall back on cheap signals such as a degree. Do those signals tell us anything?

Everything needed to check, rerun, criticise or extend this work is here. **Please try to break it.** Corrections are welcome; see *How to help* below.

## Main findings

| Finding | Number | Where |
|---|---|---|
| A minister's degree level does not predict how well they answer in Parliament | r = +0.02 [−0.12, +0.16], 279 ministers | `parliament_speech/build/facade.py` → `full/facade.csv` |
| Years of work outside politics predict it weakly | r = +0.13 [+0.03, +0.24] | same |
| There is no long decline in answer quality from the 1950s to the 2010s | Lok Sabha slope +0.001 per decade (se 0.004) | `full/analysis_ls.txt`, `full/analysis_rs.txt` |
| The 2020s are a distinct low: less engagement with the other side, more blaming | Lok Sabha unscripted mean 1.63 (2000s: 1.84); engagement 1.18; blaming 37% of answers | same |
| The 2020s drop is in Question Hour follow-ups and exchanges, not in prepared replies to debates | Lok Sabha 2020s: replies 2.00, follow-ups 1.62, exchanges 0.97 | `full/analysis_ls.txt` |
| Mostly the same ministers answered worse; worse ministers arriving explains less | 19 ministers present in both decades: −0.10 [−0.21, −0.00]; 15 of 19 fell | `build/same_minister.py` → `full/same_minister.txt` |
| A background that matches the ministry helps a little, mostly not significantly | "answers the point" +0.08 [+0.00, +0.17] | `build/domain_match.py` → `full/domain_match.txt` |

The full story, with every check and every mistake found along the way, is in `parliament_speech/RESEARCH_LOG.md` and `cabinet_education/REPORT.md`.

## How the speech marking works

- **Who and what counts:** every turn of 150+ words by a person holding Cabinet rank on that date. Written answers and papers laid on the Table are filtered out by script.
- **The draw:** up to 4 turns per minister per calendar year, by a seeded random draw (`build/full.py sample`). Nothing is picked by hand.
- **Masking:** names, parties, years and dates are replaced before marking.
- **Marking:** Claude Haiku labels each turn's type and marks it on six scales using `full/SCORE_INSTRUCTIONS.md`. The rubric is `RUBRIC_draft.md`. Results are in `full/score_out/`.
- **The headline measure** uses only unscripted turns: replies to debates, Question Hour follow-ups, and exchanges.
- **Checks** (`build/checks.py`, files in `full/check/`):
  - Claude Sonnet re-marked 270 turns.
  - Plain-English rewrites tested whether old formal English earns marks. It doesn't.
  - A model tried to guess the decade, to test the blinding.
  - 139 turns were stripped of dating clues and marked by Claude Opus.

## Known weaknesses. Read these first.

1. **Only machines did the marking.** No person has yet read a sample and judged whether the marks are right. This is the biggest gap.
2. **The scorer can tell the era.** Even with names and dates masked, a model guesses the decade 79–97% of the time from content (Five Year Plans, Covid, Chandrayaan). Scrubbing those clues cuts this to 59%. It does not remove it.
3. **Hindi turns score lower.** The plain-English rewrite check suggests this is not the damaged font in recent PDFs, but scorer bias against Hindi has not been ruled out.
4. **The splitter sometimes merges speakers,** so another member's words can run into a minister's turn.
5. **Longer turns score higher** (+0.37 per log-word). Results are adjusted for length, but the rubric may still reward it.
6. **"Blames others" depends on the model.** Haiku flags it 1.7–2× as often as Sonnet. The rise in the 2020s appears in both.
7. **The printed record may have changed.** Older debates may have been edited more before printing. This can't be controlled for.
8. **Same-minister result:** only 19 ministers carry it.

## Reproduce it

You need Python 3.10+, `numpy` and `pdftotext` (poppler-utils). Run the scripts from inside `parliament_speech/`.

```bash
pip install -r requirements.txt
cd parliament_speech

# Rerun the analysis from the published marks (seconds):
python3 build/analyse.py ls_ia+ls_sansad   # Lok Sabha, by decade and by type
python3 build/analyse.py rs                # Rajya Sabha
python3 build/facade.py ls_ia ls_sansad rs # degree and career vs answer quality
python3 build/domain_match.py ls_ia ls_sansad rs
python3 build/same_minister.py
```

To rebuild from the original debates (several GB, slow):

```bash
python3 build/fetch_all.py ls_ia       # Lok Sabha 1952–2018, Internet Archive
python3 build/fetch_all.py rs          # Rajya Sabha floor PDFs
python3 build/fetch_all.py ls_sansad   # Lok Sabha Dec 2018–2026, sansad.in
python3 build/full.py match ls_ia      # split sittings into turns, match to ministers
python3 build/full.py sample ls_ia     # seeded draw
python3 build/full.py batches ls_ia    # masked batches for marking
```

Then mark the batches with any model, or by hand, using `full/SCORE_INSTRUCTIONS.md`, and save the results in the format of `full/score_out/`. The download indexes (`ia_lok_sabha_debates_index.json`, `rs_index.csv`, `ls_sansad_index.csv`) list every source URL.

The education study's own build is in `cabinet_education/build/`, and its method is described in `cabinet_education/REPORT.md`. Its raw Wikipedia pages and the TCPD cabinet file are not included because they carry their own licences. `wiki.py` re-downloads the pages, and the TCPD Indian Cabinet dataset is available from Ashoka University's Trivedi Centre for Political Data.

## Layout

```
cabinet_education/
  REPORT.md                findings and method
  data/                    people, stints, degrees, Preparation Index by year and government
  build/                   roster, evidence extraction, coding briefs, index, dashboard
parliament_speech/
  RESEARCH_LOG.md          the full research log, including what went wrong
  RUBRIC_draft.md          the six scales
  LITERATURE_domain_expertise.md
  build/                   fetch, split, match, sample, mask, analyse, check
  full/sample_*.jsonl.gz   every drawn turn (masked text + metadata)
  full/score_out/          every mark
  full/check/              Sonnet re-marks, paraphrase, decade-guess, blind Opus check
  full/dashboard/          summary CSVs
  trial/                   the 300-turn trial that preceded the full run
```

## How to help

- **Be the human examiner.** Take turns from `full/sample_*.jsonl.gz`, mark them blind with `RUBRIC_draft.md`, and compare your marks with `full/score_out/`. Even 50 turns, spread across decades, would close the biggest gap above.
- **Read Hindi?** Check whether Hindi turns are marked fairly.
- **Find errors** in the minister matching, the turn splitting or the education coding, and open an issue with the turn id or person id.
- **Disagree with a scale or a weight?** Change it, rerun, and show what moves.

## Licence

Code and data: MIT (see `LICENSE`).

Some files come from sources with their own terms:
- Parliamentary debate text is public record from the Lok Sabha and Rajya Sabha Secretariats (sansad.in, Internet Archive scans).
- Sentences quoted from Wikipedia in `cabinet_education/build/evidence.jsonl` are CC BY-SA.
