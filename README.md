# Recursive UI/UX Skills — UI Craft v4.0.0

A token-efficient, **zero-image**, agent-native UI/UX & 3D design engineering system powered by **Okapi BM25 RAG** and visually encoded style blueprints distilled from **169 curated reference images** and production WebGL/Next.js builds.

> **Zero images live in this repository.** Every visual style is encoded into compact, AI-digestible JSON & Markdown blueprints (`feel`, `signature_composition`, `must_have_features`, `look_landmarks`, `palette_architecture`, `typography_rules`, `surface_and_lighting`, `motion_signature`, `sub_variants`, `anti_patterns`).

## Quick Start (Retrieval-First)

Do **not** load raw catalogs or `UX FEEL.txt` into your context window. Query only what your task needs:

```bash
# Retrieve exact relevant style, UX principles, interactions, 3D/dev craft & libraries
python tools/ui_catalog.py rag "<task, mood, or symptom>" --stack <web|react|nextjs|python|csharp> --budget-tokens 1200

# Generate a full structured design brief
python tools/ui_catalog.py recommend --domain "<product>" --mood "<2-4 words>" --stack react --mode <restrained|showcase>

# Inspect a single catalog section (styles | blueprints | ux | interactions | recipes | 3d-craft | libraries | scales | archives)
python tools/ui_catalog.py show blueprints --compact

# Generate modular typography tokens (css | json | xaml | qt)
python tools/ui_catalog.py scale --ratio 1.333 --base 16 --format css

# Static audit (anti-slop, accessibility, Three.js r188 shader traps, Windows motion traps, SSR hydration)
python tools/ui_catalog.py check-slop <src_dir>

# Encode your own external folder of images into zero-image blueprints (no image copies saved)
python tools/ref_encoder.py --inbox <external_folder> --out references/style_blueprints.json
```

Zero external pip dependencies for RAG, catalog lookup, `check-slop`, and benchmarks. Only `Pillow` is required for `ref_encoder.py` / `palette`.

## What's New in v4.0.0

- **Zero-Image Visually Encoded Blueprints (`references/style_blueprints.json`, `references/STYLE_GUIDE.md`):**
  - Purged all 53 legacy thumbnails & 187.6 KB legacy `encodings.json` (NASA/CMA non-UI photos + local paths).
  - Visually encoded **169** curated UI/UX references into **21** style archetypes (including **`kinetic-webgl-avant-garde`**) plus **1** explicit anti-pattern blueprint (**`caution-generic-ai-slop`**).
- **Okapi BM25 RAG Engine (`tools/rag_engine.py`):**
  - Field-weighted (`3×` ID/aliases/title, `2×` meta/tags/mood, `1×` body), stemming, domain synonym expansion, strict `--budget-tokens` packing across **185** indexed atomic chunks (including all 58 `UX FEEL.txt` principles).
- **Production 3D, PBR, Dev Studio & Compatibility Lessons (`catalog/3d_and_dev_craft.json`):**
  - Physically weighted PBR roughness (`R_final = clamp(R_base + 0.20D + 0.10G - 0.10O, 0, 1)`), Three.js r188 `#include <lights_physical_fragment>` clearcoat hook, HDRI azimuth alignment + Chrome Reflection Test Sphere, `RectAreaLight` emission parity, shadowless practical `PointLight` + on-demand shadow maps, `-66%` draw-call / `-57%` triangle LOD budgeting, `10.24 px/cm` UV texel density + `MirroredRepeatWrapping`, high-threshold bloom anti-beading, collapsible **Dev Studio Panel** + **UI Eyedropper** picker, Windows `MinAnimate=0` & `@media (any-pointer: fine)` traps, SSR Motion hydration safety, and 1:1 PIL crop verification.
- **Lean, Non-Bloating Instructions:** `SKILL.md` (`48` lines) and `TOOLS.md` (`64` lines) — minimal context overhead, zero generic filler.
- **Upgraded Static Auditor (`check-slop`):** Added 7 v4 rules catching dead Three.js r188 clearcoat chunks, `PointLight.castShadow` cubemap stalls, `prefers-reduced-motion` hover kills, `(pointer: fine)` laptop traps, SSR `typeof window` inline styles, `useReducedMotion()` hydration traps, and un-anchored instant modal swaps.

## Honest Measured Benchmarks ([`benchmarks/BENCHMARK_v4.md`](benchmarks/BENCHMARK_v4.md) · [`benchmarks/BLIND_AB_REPORT.md`](benchmarks/BLIND_AB_REPORT.md))

| Suite | Metric | Result |
|---|---|---|
| **Token Reduction** (20 tasks) | Full corpus (`66,682` est. tokens) vs RAG (`1,200` budget) | **`98.3%`** mean reduction (`0.27 ms` latency) |
| **Retrieval** (24 queries) | v3 `score_match` → v4 BM25 RAG | Hit@1 `0.917 → 0.958`, Recall@5 `0.958 → 1.000`, Hard Recall@5 `0.833 → 1.000`, MRR `0.938 → 0.979` |
| **Static Audit** (`check-slop`) | 20 labeled fixtures (10 broken / 10 clean edge cases) | `TP=10, FP=0, TN=10, FN=0` (`F1=1.000`) |
| **Visual Blueprint Encoding** | Blind randomized A/B audit (64 sample images, answer key withheld) | **`20 / 20`** `AFTER` wins (`BEFORE 4.70/10 → AFTER 9.15/10`, `+4.45`) |
| **Visual-Clue Retrieval** (16 zero-name queries) | BEFORE baseline → AFTER 169-image encoding | Hit@1 `0.562 → 1.000`, MRR `0.688 → 1.000`, max pairwise cosine `0.289 → 0.199` |

Reproduce anytime:

```bash
python tools/benchmark_v4.py
```

### Known Limitations (Disclosed Honestly)
- Token counts use `ceil(chars / 4)` heuristic (alongside `words × 1.33` in JSON).
- Static regex catches known syntax/pattern bugs — it cannot judge visual hierarchy, lighting mood, UV seams, or runtime frame pacing. Always pair with live desktop/mobile/mid-morph 1:1 visual inspection.
- Blind A/B Round 1 scores are verbatim prior to the 11 surgical text refinements listed in `benchmarks/BLIND_AB_REPORT.md`.

## Repository Layout

```text
SKILL.md                        # Lean v4.0.0 workflow (48 lines)
TOOLS.md                        # CLI & token-budget cheat sheet (64 lines)
UX FEEL.txt                     # 58 UX & animation principles (indexed atomically)
catalog/                        # styles, interactions, 3d_and_dev_craft, libraries, scales_and_rules, archives
references/style_blueprints.json # 21 visually encoded style blueprints + 1 caution blueprint (zero images)
references/STYLE_GUIDE.md       # Compact zero-image overview table
tools/rag_engine.py             # Zero-dependency Okapi BM25 retriever
tools/ui_catalog.py             # Main CLI (rag, recommend, show, search, scale, palette, encode-ref, check-slop)
tools/ref_encoder.py            # Zero-image inbox encoder
tools/asset_fetcher.py          # License-safe open-archive fetcher (NASA/CMA/robots-checked URLs)
tools/benchmark_v4.py           # Reproducible 4-suite benchmark runner
benchmarks/                     # BENCHMARK_v4.md, BLIND_AB_REPORT.md, benchmark_v4_results.json
```

## License

See [LICENSE](LICENSE). Reference visual principles were distilled into original text blueprints — zero copyrighted images are redistributed.
