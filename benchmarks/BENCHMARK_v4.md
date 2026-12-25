# UI Craft v4.0.1 — Benchmark Results

Generated: `2026-12-25T18:43:52+00:00` · Zero external ML/embedding dependencies · Corpus: **185 indexed chunks** · Token counter: `bpe-regex-subword`.

## 1. Token Usage (Full Corpus vs `rag --budget-tokens 1200`)

| Metric | Value |
|---|---|
| Full raw corpus | `281,519` bytes (~`84,708` tokens) |
| Mean RAG payload across 20 tasks | ~`1169.5` tokens |
| Mean token reduction | **`98.6%`** (min `98.6%`, max `98.7%`) |
| Mean query latency (local in-process) | `3.14 ms` |

## 2. Retrieval Quality Proof (v3 Substring vs v4 BM25 + Field Weight + Synonyms)

| Metric | v3 `score_match` | v4 BM25 RAG | Delta |
|---|---:|---:|---:|
| Hit@1 | `0.917` | **`0.917`** | `+0.0` |
| Recall@5 (24 queries) | `0.958` | **`1.0`** | `+0.042` |
| Direct queries Recall@5 (18) | `1.0` | **`1.0`** | `+0.0` |
| Hard symptom-only Recall@5 (6) | `0.833` | **`1.0`** | `+0.167` |
| Precision@5 | `0.233` | **`0.275`** | `+0.042` |
| MRR | `0.938` | **`0.951`** | `+0.013` |

### v4 Queries Not Ranked #1
- **[direct]** `neoclassical marble museum symmetry` → expected `['neoclassical']`, got top-5 `['pbr-weighted-roughness', 'neoclassical', 'hdri-reflection-calibration', 'luxury-typography', 'dev-studio-panel-pattern']`
- **[hard]** `panel pops out of thin air instead of growing from button` → expected `['origin-aware-menu', 'recipe-anchored-trigger-morph', 'ux-40-origin-awareness']`, got top-5 `['rule-anchored_motion_law', 'glassmorphism', 'ux-40-origin-awareness', 'neoclassical', 'recipe-anchored-trigger-morph']`

## 3. Static Audit (`check-slop`) Accuracy Proof (20 Labeled Fixtures)

| TP | FP | TN | FN | Precision | Recall | F1 |
|---:|---:|---:|---:|---:|---:|---:|
| `10` | `0` | `10` | `0` | **`1.0`** | **`1.0`** | **`1.0`** |

Live host scan (`src/`, 36 files): errors=`0`, warnings=`0`, info=`0`.

## 4. Blueprint Visual-Encoding Proof (BEFORE Baseline vs AFTER 169-Image Encoding)

| Metric | BEFORE (20 baseline) | AFTER (21 visually encoded) | Delta |
|---|---:|---:|---:|
| Mean pairwise cosine (lower = more distinct) | `0.048` | **`0.075`** | `+0.027` |
| Max pairwise cosine (closest 2 styles) | `0.289` | **`0.198`** | `-0.091` |
| Mean concrete hex colors / style | `4` | **`13.52`** | `+9.52` |
| Mean numeric CSS/ratio constraints / style | `1.45` | **`6.62`** | `+5.17` |
| Mean unique visual terms / style | `140.3` | **`622.7`** | `+482.4` |
| Blind Visual-Clue Hit@1 (16 queries) | `0.562` | **`1.0`** | `+0.438` |
| Blind Visual-Clue Recall@3 (16 queries) | `0.812` | **`1.0`** | `+0.188` |
| Blind Visual-Clue MRR | `0.688` | **`1.0`** | `+0.312` |

## Notes
- Token counts use `bpe-regex-subword` (deterministic BPE-aligned subword splitting; automatically switches to `tiktoken` `cl100k_base` when installed).
- Static checks (`check-slop`) cover syntax and code patterns; runtime checks (`audit-live`) cover overflow, console/WebGL errors, broken images, keyboard focus visibility, frame pacing, and 1:1 crops.
- Live head-to-head build results and visual snapshots are recorded in `benchmarks/BLIND_AB_REPORT.md`.
- LLM-executed blueprint encoding, Round 1/Round 2 critique, live A/B builds, and blind visual judge passes ran on **Gemini Helium (High)** (`gemini-helium-high`). Suites 1–3 and the blueprint vector/cue metrics in Suite 4 are deterministic Python stdlib runs.
