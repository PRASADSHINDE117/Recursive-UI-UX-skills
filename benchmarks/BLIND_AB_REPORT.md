# UI Craft v4.0.1 — Blind A/B Evaluation Report

## 1. Live Head-to-Head Web Build (`M-04 // Studio Monitor Controller`)

Two isolated builder subagents ran in parallel on the same model with zero shared conversation history and a SHA-256 locked prompt (`32567A358F1633E6DA10CE34E38B8E37E77928A4F2927FF0C8FCAB422BDA3883`).

- **Control:** Forbidden from reading `ui-craft/` or any workspace file.
- **UI Craft v4:** Read `SKILL.md`, ran `ui_catalog.py rag` (`~1,370/1,400` tokens), generated typography with `scale --ratio 1.333`, and audited output with `check-slop`.

An independent visual judge reviewed desktop (`1440×900`), full-page, mobile (`390×844`), and 1:1 hero crop captures under randomized labels (`build_1` / `build_2`) with the source mapping withheld.

| Metric | Without Skill (`control`) | With UI Craft v4 (`skill`) | Delta |
|---|---:|---:|---:|
| Blind visual judge total | `7.5 / 10` | **`9.0 / 10`** | **`+1.5`** |
| Craft fidelity | `1.6 / 2` | **`1.9 / 2`** | `+0.3` |
| Typography & hierarchy | `1.6 / 2` | **`1.9 / 2`** | `+0.3` |
| Hardware tactility | `1.6 / 2` | **`1.7 / 2`** | `+0.1` |
| Anti-slop cleanliness | `1.5 / 2` | **`1.7 / 2`** | `+0.2` |
| Mobile parity (`390×844`) | `1.2 / 2` | **`1.8 / 2`** | **`+0.6`** |
| `check-slop` findings | `1 error, 3 warnings, 2 info` | **`0 errors, 0 warnings, 0 info`** | Clean |
| Desktop / mobile overflow | `0 px / 0 px` | `0 px / 0 px` | Parity |

Notes from the judge:
- `skill` nailed the warm putty ground, perforated `AC-01` talkback grille, calibrated dial ticks matching `-18.0 dB`, borderless `4×2` specification matrix, chunky calibration faders, and collision-free `390×844` mobile header. (The orange box on its desktop top-left logo is the active `:focus-visible` ring triggered by `audit-live`'s keyboard Tab check.)
- `control` fit the full chassis inside `1440×900` and drew live RTA spectrum bars, but collided the wrapped `M-04` wordmark onto the top-left chassis screw on mobile, left `outline: none` without a replacement ring, used blanket `overflow-x: hidden`, skipped `SEC 02`, and showed slight dial-ring aliasing.

| Without Skill (`7.5 / 10`) | With UI Craft v4 (`9.0 / 10`) |
|---|---|
| ![M-04 without skill](ab_without_skill.jpg) | ![M-04 with UI Craft v4](ab_with_skill.jpg) |

---

## 2. Style Blueprint Encoding: Round 1 Blind A/B + Round 2 Verification

### Round 1 (Randomized `Draft A` / `Draft B`, Metadata Stripped)
Two critics visually checked **64 real reference images** (3 per style + 1 anti-pattern reference) against shuffled baseline (`BEFORE`) and 169-image encoded (`AFTER`) drafts with the answer key withheld.

- **Result:** `AFTER` won **20 / 20** pairs (`BEFORE 0`, `TIE 0`).
- **Mean score:** `4.70 / 10` (`BEFORE`) → **`9.15 / 10`** (`AFTER`, `+4.45`).
- **Standalone additions:** `kinetic-webgl-avant-garde` (`9.0 / 10`), `caution-generic-ai-slop` (`9.0 / 10`).

### Round 2 (Post-Refinement Verification)
All 11 entries flagged for targeted fixes in Round 1 were re-checked against inbox imagery by a separate verifier subagent.

- **Resolved:** `11 / 11` Round 1 issues confirmed fixed.
- **Mean Round 2 score:** **`9.25 / 10`** (`minimalism`, `braun-industrial`, `caution-generic-ai-slop` at `9.5`; `kinetic-webgl-avant-garde`, `luxury-typography` at `9.4`; `gothic` at `9.3`).
- Four minor wording slips spotted during Round 2 (`mixed-media` honeycomb forehead and metal fan, `retro-terminal` ANSI label and single-line viewfinder corners, `swiss-design` monospace body option, `y2k-aesthetic` extended width vs tracking) were patched directly in `references/style_blueprints.json`.
