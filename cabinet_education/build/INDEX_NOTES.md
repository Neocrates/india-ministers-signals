# Index coding: judgement calls and known inconsistencies

The round-2 coding (`slices/index_N.csv`) was done in four parallel slices against `INDEX_BRIEF.md`.
These are the points a reviewer should know about.

## Applied in `index.py`
- **Credential quality applies only to earned degrees.** Some slices gave an institution tier to people who attended a college without graduating (Sharad Pawar, S. K. Patil, Smriti Irani, Amit Shah and others). The tier is kept in the data but ignored in scoring.
- **Unknown career field means Unknown track record.** The brief offered no Unknown career level, so coders forced None or Modest. Those rows are scored as missing, not zero.
- **College lecturers count as Substantial, as the brief defines.** Pranab Mukherjee and Rajnath Singh (each about 6 years) were raised from Modest to Substantial.

## Left as coded (differences between slices worth knowing)
- **Tier rule.** Slice 1 used the higher tier of the formative and the highest degree (Ajit Singh: IIT; Shourie: St Stephen's; Dinesh Trivedi: St Xavier's). The other slices used the highest degree only (Ram Mohan Naidu: LIU MBA = T2 despite Purdue).
- **Freedom-movement figures with another real profession** got that profession: Maulana Azad (journalism, Distinguished), Harekrushna Mahatab (journalism), Nehru (law, Modest, scholarly Substantial).
- **Trade-union careers** count as a profession (George Fernandes, Indrajit Gupta, Nanda, Asoka Mehta, Chaturanan Mishra).
- **Senior-advocate borderlines:** Ravi Shankar Prasad and Salman Khurshid are Substantial; Ashoke Sen and Ashwani Kumar are Distinguished.

## Credential integrity flags
- **False:** Ghani Khan Choudhury (barrister claim found false by an election tribunal); Mamata Banerjee ("PhD" from a non-existent East Georgia University).
- **Disputed:** Narendra Modi (degree authenticity); Ramesh Pokhriyal (honorary or unrecognised doctorates presented as earned).
- **Inconsistent:** declarations differ across affidavits or bios. Amit Shah, Smriti Irani, Sharad Pawar, Arjun Munda, Chirag Paswan, Nitin Gadkari, Mukhtar Abbas Naqvi, Lalan Singh, K. Chandrashekar Rao, Harsimrat Badal, I. K. Gujral, Biju Patnaik, Arif Mohammad Khan, Jaffer Sharief, Shatrughan Sinha, Shahnawaz Hussain.

## Weakest codings (Low confidence)
- **Profession coded from general knowledge without a cited page:** Prakash Javadekar, Pralhad Joshi, Bhajan Lal, C. H. Bhabha, G. Venkatraman.
- **Thin records:** Sis Ram Ola, Sriprakash Jaiswal, Kyndiah, Jalagam Vengala Rao, Kariya Munda, Kantilal Bhuria, H. R. Gokhale (judgeship unconfirmed).

## Changes on 3 December 2026
- **Renamed.** "Education & Competence Index" is now the Preparation Index; Attainment, Quality and Track record are now Degree level, Degree credibility and Career. The scoring is unchanged.
- **Era tables count each person once,** in the era they first reached Cabinet rank. The earlier tables counted a person in every era they served in (461 entries for 382 people).
- **Sanjaya Sinh is left out of the index.** `ROSTER_NOTES.md` excludes him as a Minister of State, but he was still in `people_education.csv`.
- **`t1_basis` column.** 36 of the 117 premier ratings rest only on the pre-1960 old-university rule (`pre1960_rule`); the rest name an institution the brief lists for any year (`listed`). The split is by matching institution names in `index.py`, with two manual overrides.
- **Two switches** in `index.py` and on the dashboard: rate the old universities as regular colleges, and count politics as a modest career.
- **Four-way group** (degree and career / degree only / career only / neither) uses `career_level`, so scholarly writing alone does not count as a career.
