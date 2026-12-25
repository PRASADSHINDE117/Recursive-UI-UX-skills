# UI Craft v4.0.0 — CLI & Tooling Guide

Zero external pip dependencies for RAG, catalog queries, `check-slop`, and benchmarks. Only `Pillow` is required for `ref_encoder.py` / `palette`.

## 1. Primary Retrieval (`rag`) — Use This First

```bash
python ui-craft/tools/ui_catalog.py rag "<query>" --budget-tokens 1200 --top-k 8 [--stack react] [--types style,ux_principle,interaction,craft_3d_dev,library,rule] [--format md|json]
```

- Runs **Okapi BM25** with field boosting (`id`/`aliases`/`title` 3×, `meta`/`tags`/`mood` 2×, body 1×), lightweight stemming, and domain synonym expansion.
- Indexes all **21 styles/blueprints** (+ 1 caution anti-pattern archetype, encoded from 169 reference images), **58 UX principles**, **40 interactions + 14 recipes**, **13 3D/PBR/dev-tooling patterns**, **23 libraries**, and **layout/motion rules**.
- Hard-caps output within `--budget-tokens` (uses `tiktoken` `cl100k_base` when installed, else deterministic BPE-aligned regex subword counting; prints exact method & count).

## 2. Design Brief, Lookup, Tokens & Palette

```bash
# Structured brief (styles + blueprint + libs + UX principles + 3D/dev craft when relevant)
python ui-craft/tools/ui_catalog.py recommend --domain "<product>" --mood "<2-4 words>" --stack <web|react|python|csharp> --mode <auto|restrained|showcase> [--style <id>]

# Compact single-section inspection (styles | blueprints | ux | interactions | recipes | 3d-craft | libraries | scales | laws | ratios | gates | archives)
python ui-craft/tools/ui_catalog.py show <kind> [id] [--compact]

# Modular type scale tokens
python ui-craft/tools/ui_catalog.py scale --ratio <1.2|1.25|1.333|1.414|1.5|1.618> --base 16 --format <css|json|xaml|qt>

# Probe palette from a local image without writing any image copy
python ui-craft/tools/ui_catalog.py palette --from <image_path>
```

## 3. Zero-Image Reference Encoding (`--inbox`)

Images live strictly **outside** the repo (e.g. `ui-craft-ref-inbox/<style_id>/`). `ref_encoder.py` extracts objective metrics (palette, luminance, contrast, negative space, edge density, axis bias, seam delta) into `references/style_blueprints.json` without saving thumbnails, ASCII maps, or local absolute paths:

```bash
python ui-craft/tools/ref_encoder.py --inbox "ui-craft-ref-inbox" --out "ui-craft/references/style_blueprints.json"
```

## 4. Static & Live Visual Audits (`check-slop` + `audit-live`)

```bash
python ui-craft/tools/ui_catalog.py check-slop <src_dir>
python ui-craft/tools/ui_catalog.py audit-live <url_or_html> --out-dir audit_shots
```

`check-slop` catches known static pattern defects (accessibility focus traps, decorative status dots, border soup, dead Three.js r188 clearcoat chunks, `PointLight.castShadow` stalls, `prefers-reduced-motion` hover kills, `(pointer: fine)` laptop traps, SSR `typeof window` inline styles, instant modal swaps). `audit-live` covers runtime & visual checks in headless Chromium + Pillow: desktop (`1440×900`) and mobile (`390×844`) overflow, reduced-motion overflow, console/page/WebGL errors, broken images, keyboard `:focus-visible` detection, `requestAnimationFrame` timing, and 1:1 zoomed crops.

## 5. Benchmarks

```bash
python ui-craft/tools/benchmark_v4.py
```

Measures (1) token reduction vs raw full-corpus read across 20 tasks, (2) v3 `score_match` vs v4 BM25 RAG (`Hit@1`, `Recall@5`, `Precision@5`, `MRR`) across 24 labeled queries (including symptom-only prompts), and (3) `check-slop` `TP/FP/FN/Precision/Recall/F1` across 20 labeled fixtures + a live scan. Saves outputs to `benchmarks/BENCHMARK_v4.md` and `benchmarks/benchmark_v4_results.json`.

## 6. Cross-Stack Defaults

| Stack | Tokens | Preferred Primitives | Anchored Motion |
|---|---|---|---|
| HTML/CSS/JS | `scale --format css` | `<dialog>`, `<details>` | Web Animations / FLIP `ease-in-out`, `clip-path` |
| React / Next.js | CSS vars / `@theme` | `shadcn/ui`, `Radix`, `Lucide` | `motion/react` `layoutId`, `AnimatePresence`, `useSpring` |
| Python | `scale --format qt` | `PySide6`, `NiceGUI`, `Textual` | `QPropertyAnimation` (`InOutCubic`) from trigger rect |
| C# (.NET / Unity) | `scale --format xaml` | `Avalonia`, `WPF UI`, `UI Toolkit` | `QuadraticEase` `EaseInOut` via `RenderTransformOrigin` |
