# UI Craft v4.0.2 — Blind A/B Evaluation Report

## 1. Live Build Benchmark A — `AETHER` (Dark Telemetry Workspace)

Two isolated subagents ran on the same model with zero shared conversation history and a SHA-256 locked prompt (`70009B3396286103C1E3BFB4F69AD4EB4EBD194899216DB504B3D518AD1C51E0`).

- **Control:** Forbidden from reading `ui-craft/` or any workspace file.
- **UI Craft v4:** Read `SKILL.md`, ran `ui_catalog.py rag` (`~1,562/1,600` tokens), generated typography with `scale --ratio 1.25`, and audited with `check-slop`.

An independent judge scored randomized `build_1` / `build_2` desktop, full-page, mobile (`390×844`), and 1:1 hero crop captures with source mapping withheld.

| Metric | Without Skill (`control`) | With UI Craft v4 (`skill`) | Delta |
|---|---:|---:|---:|
| Blind visual judge total | `5.6 / 10` | **`8.5 / 10`** | **`+2.9`** |
| Craft fidelity | `1.0 / 2` | **`1.8 / 2`** | `+0.8` |
| Typography & hierarchy | `1.4 / 2` | **`1.7 / 2`** | `+0.3` |
| Data & controls | **`1.8 / 2`** | `1.6 / 2` | `-0.2` |
| Anti-slop cleanliness | `0.5 / 2` | **`1.9 / 2`** | **`+1.4`** |
| Mobile parity (`390×844`) | `0.9 / 2` | **`1.5 / 2`** | **`+0.6`** |
| `check-slop` findings | `1 error, 4 warnings, 5 info` | **`0 errors, 0 warnings, 1 info`** | Clean |
| Console / overflow errors | `0 / 0 px` | `0 / 0 px` | Parity |

Key contrast:
- `control` produced ~34 colored status dots, nested rounded card soup, a glowing cyan SVG waveform stroke, `outline: none` without replacement ring, `animation-duration: 0.01ms !important`, a typo (`AP-NORT-02`), and truncated cluster names on mobile (`HEL...`, `KES...`, `ORI...`).
- `skill` delivered pure monochrome OLED hairline telemetry with bracketed inverted white controls (`[ US-EAST ]`, `[ ALL ]`, `[ CMD ]`), zero status dots, zero glow halos, a 24-blade rack equalizer, and clean `390×844` mobile framing. Judge rough edges noted on `skill`: one unlabeled dotted waveform line, small mobile SVG tick labels, and 16 bars drawn under a `24 BLADES` mobile heading.

| Without Skill (`5.6 / 10`) | With UI Craft v4 (`8.5 / 10`) |
|---|---|
| ![AETHER without skill](ab_dark_without_skill.jpg) | ![AETHER with UI Craft v4](ab_dark_with_skill.jpg) |

---

## 2. Live Build Benchmark B — `M-04` (Braun Industrial Hardware)

Same isolated setup, SHA-256 locked prompt (`32567A358F1633E6DA10CE34E38B8E37E77928A4F2927FF0C8FCAB422BDA3883`).

| Metric | Without Skill (`control`) | With UI Craft v4 (`skill`) | Delta |
|---|---:|---:|---:|
| Blind visual judge total | `7.5 / 10` | **`9.0 / 10`** | **`+1.5`** |
| Craft fidelity | `1.6 / 2` | **`1.9 / 2`** | `+0.3` |
| Typography & hierarchy | `1.6 / 2` | **`1.9 / 2`** | `+0.3` |
| Hardware tactility | `1.6 / 2` | **`1.7 / 2`** | `+0.1` |
| Anti-slop cleanliness | `1.5 / 2` | **`1.7 / 2`** | `+0.2` |
| Mobile parity (`390×844`) | `1.2 / 2` | **`1.8 / 2`** | **`+0.6`** |
| `check-slop` findings | `1 error, 3 warnings, 2 info` | **`0 errors, 0 warnings, 0 info`** | Clean |
| Console / overflow errors | `0 / 0 px` | `0 / 0 px` | Parity |

Key contrast:
- `skill` built the warm putty surface, perforated `AC-01` talkback grille, calibrated `-18.0 dB` dial ticks, borderless `4×2` specification matrix, chunky calibration faders, and collision-free `390×844` mobile header.
- `control` drew live green RTA bars, but wrapped `M-04` directly over the top-left chassis screw on mobile, left `outline: none` without a replacement ring, skipped `SEC 02`, and showed slight dial-ring aliasing.

| Without Skill (`7.5 / 10`) | With UI Craft v4 (`9.0 / 10`) |
|---|---|
| ![M-04 without skill](ab_without_skill.jpg) | ![M-04 with UI Craft v4](ab_with_skill.jpg) |

---

## 3. Style Blueprint Encoding: Round 1 Blind A/B + Round 2 Verification

### Round 1 (Randomized `Draft A` / `Draft B`, Metadata Stripped)
Two critics visually inspected **64 real reference images** (3 per style + 1 anti-pattern reference) against shuffled baseline (`BEFORE`) and 169-image encoded (`AFTER`) drafts with the answer key withheld.

- **Result:** `AFTER` won **20 / 20** pairs (`BEFORE 0`, `TIE 0`).
- **Mean score:** `4.70 / 10` (`BEFORE`) → **`9.15 / 10`** (`AFTER`, `+4.45`).
- **Standalone additions:** `kinetic-webgl-avant-garde` (`9.0 / 10`), `caution-generic-ai-slop` (`9.0 / 10`).

### Round 2 (Post-Refinement Verification)
All 11 entries flagged in Round 1 were re-checked against inbox imagery by a separate verifier subagent.

- **Resolved:** `11 / 11` confirmed fixed (`9.25 / 10` mean score; `minimalism`, `braun-industrial`, and `caution-generic-ai-slop` at `9.5`; `kinetic-webgl-avant-garde` and `luxury-typography` at `9.4`; `gothic` at `9.3`).
- Four minor Round 2 wording slips (`mixed-media` honeycomb forehead and metal fan, `retro-terminal` ANSI label and single-line viewfinder corners, `swiss-design` monospace body option, `y2k-aesthetic` extended width vs tracking) were patched directly into `references/style_blueprints.json`.
