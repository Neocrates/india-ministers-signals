# Roster method and decisions

**Scope:** Cabinet-rank Union ministers (including PM and Deputy PM) from 15 Aug 1947 to 2 Dec 2026.
Excludes Ministers of State (independent charge or not), Deputy Ministers, and the pre-independence Interim Government (Sept 1946 – Aug 1947).

**Source:** the Cabinet section of each English Wikipedia ministry article (28 governments, First Nehru → Third Modi),
cached in `raw/ministries/`, parsed by `build/roster.py`. Parsing stops at the first Ministers of State / Deputy heading.
Rows whose note says a Minister of State held the portfolio ("MoS (I/C) was responsible") are dropped (`junior_flag=Y`).

**Validation:** for 1990–2021 the roster was compared government by government with TCPD-ICoM
(Trivedi Centre for Political Data, Ashoka University; built from Cabinet Secretariat records), saved in `raw/`.
Run `build/tcpd_check.py`. After name-spelling differences, the remaining disagreements were resolved as follows:

| Government | Person | TCPD | Wikipedia | Decision |
|---|---|---|---|---|
| Chandra Shekhar (1990-91) | Sanjaya Sinh | MoS(IC) Communications | cabinet table | **Excluded** (official rank MoS(IC)) |
| Narasimha Rao (1991-96) | S. B. Nyamagouda | Cabinet, Coal 1991-93 | not in cabinet | Not added: sole-source; Coal was held at MoS level; flag for review |
| Vajpayee II (1998-99) | Som Pal (Shastri) | Cabinet, Agriculture + an MoS row | not in cabinet | Not added: TCPD internally inconsistent; flag for review |
| Vajpayee III (1999-2004) | Sharad Pawar | Cabinet, Civil Aviation 1999-2004 | — | TCPD error (Pawar was in opposition; Civil Aviation was Sharad Yadav). Keep Wikipedia |
| Modi I (2014-19) | Babul Supriyo | Cabinet 2014-16 | MoS | TCPD error. Keep Wikipedia |
| Modi I (2014-19) | Mukhtar Abbas Naqvi | MoS throughout | Cabinet from Sept 2017 | Keep Wikipedia (elevated in Sept 2017 reshuffle) |

Before 1990 there is no machine-readable official roster to check against; the Wikipedia roster with MoS filtering is used as is.
Counts by government are "everyone who held Cabinet rank at any point during that government", so long governments
with reshuffles (Indira III, Rajiv II, Vajpayee III, Manmohan II) have more people than any single-day Cabinet.
`data/yearly_snapshot.csv` gives the single-day (1 July) view.
