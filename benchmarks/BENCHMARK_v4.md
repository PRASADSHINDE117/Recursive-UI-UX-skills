# UI Craft v4.0.0 — Honest 4-Suite Benchmark Report

Generated: `2026-12-25T18:22:59+00:00` · Zero external ML/embedding dependencies · Corpus: **185 indexed atomic chunks** · Zero images in repo.

> **Disclosure:** Token counts use the transparent `ceil(chars / 4)` heuristic (alongside `words × 1.33` in JSON). Retrieval ground-truth labels include 6 hard symptom-only queries and 16 blind visual-clue queries containing zero style names. Every miss, false positive, and false negative is printed below verbatim.

## 1. Token Reduction Proof (Full Corpus vs `rag --budget-tokens 1200`)

| Metric | Value |
|---|---|
| Full raw corpus | `269,270` bytes (~`66,682` tokens) |
| Mean RAG payload across 20 tasks | ~`1137.7` tokens |
| Mean token reduction | **`98.3%`** (min `98.2%`, max `98.6%`) |
| Mean query latency (local in-process) | `0.27 ms` |

## 2. Retrieval Quality Proof (v3 Substring vs v4 BM25 + Field Weight + Synonyms)

| Metric | v3 `score_match` | v4 BM25 RAG | Delta |
|---|---:|---:|---:|
| Hit@1 | `0.917` | **`0.958`** | `+0.041` |
| Recall@5 (24 queries) | `0.958` | **`1.0`** | `+0.042` |
| Direct queries Recall@5 (18) | `1.0` | **`1.0`** | `+0.0` |
| Hard symptom-only Recall@5 (6) | `0.833` | **`1.0`** | `+0.167` |
| Precision@5 | `0.233` | **`0.275`** | `+0.042` |
| MRR | `0.938` | **`0.979`** | `+0.041` |

### v4 Queries NOT Ranked #1 (Honest Log)
- **[hard]** `panel pops out of thin air instead of growing from button` → expected `['origin-aware-menu', 'recipe-anchored-trigger-morph', 'ux-40-origin-awareness']`, got top-5 `['rule-anchored_motion_law', 'ux-40-origin-awareness', 'glassmorphism', 'neoclassical', 'recipe-anchored-trigger-morph']`

## 3. Static Audit (`check-slop`) Accuracy Proof (20 Labeled Fixtures)

| TP | FP | TN | FN | Precision | Recall | F1 |
|---:|---:|---:|---:|---:|---:|---:|
| `10` | `0` | `10` | `0` | **`1.0`** | **`1.0`** | **`1.0`** |

Live host scan (`src/`, 36 files): errors=`0`, warnings=`0`, info=`0`.

## 4. Blueprint Visual-Encoding Proof (BEFORE Baseline vs AFTER 169-Image Encoding)

| Metric | BEFORE (20 baseline) | AFTER (21 visually encoded) | Delta |
|---|---:|---:|---:|
| Mean pairwise cosine (lower = more distinct) | `0.048` | **`0.075`** | `+0.027` |
| Max pairwise cosine (closest 2 styles) | `0.289` | **`0.199`** | `-0.09` |
| Mean concrete hex colors / style | `4` | **`13.52`** | `+9.52` |
| Mean numeric CSS/ratio constraints / style | `1.45` | **`6.62`** | `+5.17` |
| Mean unique visual terms / style | `140.3` | **`622.3`** | `+482.0` |
| Blind Visual-Clue Hit@1 (16 queries) | `0.562` | **`1.0`** | `+0.438` |
| Blind Visual-Clue Recall@3 (16 queries) | `0.812` | **`1.0`** | `+0.188` |
| Blind Visual-Clue MRR | `0.688` | **`1.0`** | `+0.312` |

### What Static Regex & Offline Metrics Cannot Catch
- Static regex cannot judge visual hierarchy, aesthetic mood, lighting quality, or UV seam perception.
- Dynamic runtime bugs (e.g. offscreen z-fighting, WebGL draw-call spikes, mid-morph easing feel) require live headless browser + 1:1 zoomed PIL crops.
- Fixtures test single known defect patterns; unseen CSS-in-JS abstractions or aliased Three.js helpers can evade regex (potential FN).
- Blind visual-clue queries were authored after inspecting the curated style families; independent human review on new unseen projects remains the ultimate proof.
