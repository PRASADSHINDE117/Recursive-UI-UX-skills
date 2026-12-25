# Recursive UI/UX Skills — UI Craft v4.0.1

Agent-native UI/UX and 3D design engineering system built around **Okapi BM25 RAG**, **21 zero-image style blueprints** distilled from **169 curated reference images**, **58 UX & animation principles**, and automated static + headless browser verification.

## Side-by-Side Live Benchmark (Same Model, Same Prompt)

Two isolated subagents ran on the exact same model and SHA-256 locked prompt (`32567A35…BDA3883`) to build **M-04 // Studio Monitor Controller** in Braun Industrial styling. One had zero access to the repo; the other followed `SKILL.md` (`rag` + `scale` + `check-slop`). An independent judge scored both blindly from desktop (`1440×900`), mobile (`390×844`), and 1:1 hero crop screenshots.

| Without Skill (`7.5 / 10`) | With UI Craft v4 (`9.0 / 10`) |
|---|---|
| ![M-04 built without UI Craft](benchmarks/ab_without_skill.jpg) | ![M-04 built with UI Craft v4](benchmarks/ab_with_skill.jpg) |
| `check-slop`: 1 error, 3 warnings, 2 info · mobile header collision (`M-04` overlaps chassis screw) · skipped `SEC 02` | `check-slop`: **0 errors, 0 warnings, 0 info** · perforated `AC-01` grille · calibrated `-18.0 dB` dial ticks · clean `390×844` mobile layout |

Full breakdown and Round 2 blueprint scores live in [`benchmarks/BLIND_AB_REPORT.md`](benchmarks/BLIND_AB_REPORT.md). *(Note: the thin orange border on the top-left logo in the `With UI Craft v4` capture is the active `:focus-visible` ring from `audit-live`'s automated Tab keypress check.)*

## Quick Start

Skip loading raw catalogs or `UX FEEL.txt` into your context window. Query only what the task needs:

```bash
# Retrieve exact style, UX principles, interactions, 3D/dev patterns, and libraries
python tools/ui_catalog.py rag "braun industrial audio controller" --stack html --budget-tokens 1200

# Build a structured design brief
python tools/ui_catalog.py recommend --domain "audio hardware" --mood "tactile matte" --stack react --mode showcase

# Inspect one catalog section (styles | blueprints | ux | interactions | recipes | 3d-craft | libraries | scales | archives)
python tools/ui_catalog.py show blueprints --compact

# Generate modular typography tokens (css | json | xaml | qt)
python tools/ui_catalog.py scale --ratio 1.333 --base 16 --format css

# Static audit + live Playwright runtime & 1:1 PIL crop audit
python tools/ui_catalog.py check-slop <src_dir>
python tools/ui_catalog.py audit-live <url_or_html> --out-dir audit_shots

# Encode an external folder of images into zero-image blueprints (no image copies saved)
python tools/ref_encoder.py --inbox <external_folder> --out references/style_blueprints.json
```

RAG, catalog queries, `check-slop`, and offline benchmarks use Python stdlib only. `Pillow` enables `ref_encoder.py` and `palette`; `Playwright` enables `audit-live`. Installing `tiktoken` upgrades token counting automatically from the built-in BPE-aligned regex tokenizer to `cl100k_base`.

## What's Inside

- **Zero-Image Reference Library (`references/style_blueprints.json`, `references/STYLE_GUIDE.md`):** 21 style blueprints (including `kinetic-webgl-avant-garde`) plus 1 anti-pattern reference (`caution-generic-ai-slop`). Every entry captures feel, composition, structural features, look landmarks, palette architecture, typography, surface/lighting, motion, sub-variants, and anti-patterns. Only the 2 comparison captures in `benchmarks/` ship as images; `references/`, `catalog/`, and `tools/` stay strictly text-only.
- **Okapi BM25 RAG (`tools/rag_engine.py`):** Field-weighted (`3×` ID/aliases/title, `2×` metadata/tags, `1×` body), stemming, domain synonym expansion, sentence/word-boundary clipping, and strict `--budget-tokens` packing across 185 indexed chunks (including all 58 principles in `UX FEEL.txt`).
- **3D, PBR, Dev Studio & Compatibility Rules (`catalog/3d_and_dev_craft.json`):** 13 engineering patterns from real WebGL and Next.js builds: weighted PBR roughness (`clamp(R_base + 0.20D + 0.10G - 0.10O, 0, 1)`), Three.js r188 `#include <lights_physical_fragment>` clearcoat hooks, HDRI window azimuth + chrome sphere tests, `RectAreaLight` emission parity, shadowless practical point lights, on-demand shadow maps and LOD filler boxes, `10.24 px/cm` UV density and `MirroredRepeatWrapping`, high-threshold bloom anti-beading, collapsible Dev Studio Panel + UI Eyedropper picking, Windows `MinAnimate=0` / `@media (any-pointer: fine)` rules, SSR Motion hydration safety, and 1:1 PIL crop verification.
- **Dual Verification (`check-slop` + `audit-live`):** Static checks catch focus traps, decorative status dots, border soup, dead Three.js clearcoat chunks, `PointLight.castShadow` stalls, `prefers-reduced-motion` hover kills, and SSR hydration mismatches. `audit-live` drives headless Chromium + Pillow to measure desktop/mobile/reduced-motion overflow, console and WebGL errors, broken images, keyboard `:focus-visible` state, and `requestAnimationFrame` pacing.
- **Lean Docs:** `SKILL.md` (49 lines) and `TOOLS.md` (64 lines).

## Benchmark Numbers ([`benchmarks/BENCHMARK_v4.md`](benchmarks/BENCHMARK_v4.md))

| Benchmark | Metric | Result |
|---|---|---|
| Token efficiency (20 tasks) | Full corpus (`84,708` subword tokens) vs `rag --budget-tokens 1200` | **`98.6%`** reduction (`3.14 ms` in-process latency) |
| Retrieval (24 queries) | v3 substring vs v4 BM25 RAG | Hit@1 `0.917`, Recall@5 `1.000`, hard symptom-only `1.000`, MRR `0.951` |
| Static audit (`check-slop`) | 20 labeled fixtures (10 broken / 10 clean) | `TP=10, FP=0, TN=10, FN=0` (`F1=1.000`) |
| Blueprint Round 1 (blind A/B) | Baseline vs 169-image encoding (64 sample images) | **`20 / 20`** wins (`4.70 → 9.15 / 10`, `+4.45`) |
| Blueprint Round 2 (verified) | 11 refined entries re-checked against imagery | **`11 / 11`** resolved (`9.25 / 10` mean) |
| Visual-clue retrieval (16 queries) | Baseline vs 169-image encoding (zero style names) | Hit@1 `0.562 → 1.000`, max pairwise cosine `0.289 → 0.198` |
| Live A/B build (blind judge) | Control vs UI Craft v4 on `M-04` prompt | **`7.5 → 9.0 / 10`** (`check-slop`: `6` findings → `0`) |

Reproduce anytime:

```bash
python tools/benchmark_v4.py
```

## Layout

```text
SKILL.md                        # v4.0.1 entry workflow (49 lines)
TOOLS.md                        # CLI flags & cross-stack defaults (64 lines)
UX FEEL.txt                     # 58 UX & animation principles (indexed by RAG)
catalog/                        # styles, interactions, 3d_and_dev_craft, libraries, scales_and_rules, archives
references/style_blueprints.json # 21 visually encoded blueprints + 1 caution blueprint (zero images)
references/STYLE_GUIDE.md       # Compact style index table
tools/rag_engine.py             # Okapi BM25 retriever + BPE-aligned subword token counter
tools/ui_catalog.py             # CLI (rag, recommend, show, search, scale, palette, encode-ref, check-slop, audit-live)
tools/visual_audit.py           # Playwright + Pillow runtime & 1:1 crop auditor
tools/ref_encoder.py            # Zero-image inbox blueprint encoder
tools/asset_fetcher.py          # License-safe open-archive fetcher (NASA/CMA/robots-checked URLs)
tools/benchmark_v4.py           # Reproducible 4-suite benchmark runner
benchmarks/                     # BENCHMARK_v4.md, BLIND_AB_REPORT.md, JSON results, 2 live A/B proof captures
```

## License

See [LICENSE](LICENSE). Style principles are distilled into original text blueprints; copyrighted reference images are not redistributed.
