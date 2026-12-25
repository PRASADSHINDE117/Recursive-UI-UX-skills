---
name: ui-craft
version: 4.0.0
description: Token-efficient, zero-image UI/UX & 3D design engineering system. Uses Okapi BM25 RAG to retrieve only relevant styles, 58 UX principles, 40 interactions, 13 production 3D/PBR/dev-tooling lessons, and 23 cross-stack libraries within strict token budgets.
---

# UI Craft v4.0.0 — Retrieval-First, Anchored, Zero-Slop Design Engineering

> **Core rule:** Do **not** read raw catalog files or `UX FEEL.txt` into context. Query `ui_catalog.py rag` with a token budget first. Zero image binaries live in this repo.

## 0. Pick Mode First

| Mode | Use When | Budget |
|---|---|---|
| **`restrained`** | Utilities, SaaS, docs, editorial stores, forms, calm apps | 1 focal anchor + ≤3 calm micro-interactions. Whitespace and value shifts lead. |
| **`showcase`** | Launches, portfolios, 3D/WebGL stages, *"eye candy / reactive"* | 1 centerpiece interactive stage + ≤5 choreographed touches under ONE material language. |

## 1. Workflow (Minimum Tokens, Maximum Proof)

1. **Inspect host dependencies first.** Reuse installed engines (`react`, `motion`, `lucide-react`, `three`, `gsap`, Qt, Avalonia).
2. **Retrieve exact rules via BM25 RAG** (default `1200` tokens):
   ```bash
   python ui-craft/tools/ui_catalog.py rag "<task, mood, or symptom>" --stack <web|react|python|csharp> --budget-tokens 1200
   ```
   Use `--types style,ux_principle,interaction,craft_3d_dev,library,rule` to narrow further. For a full structured brief run `recommend`.
3. **Typography & tokens:** Run `ui_catalog.py scale --ratio <r> --base 16 --format <css|json|xaml|qt>`. Extract palette from real product images via `ui_catalog.py palette --from <img>` (zero copies saved).
4. **Anchored Ease-In-Out Continuity:** Menus, search overlays, drawers, and detail sheets **originate from and return to the trigger button** (`transform-origin`, `clip-path`, or `layoutId`; `320–500ms cubic-bezier(0.77, 0, 0.175, 1)`). Never teleport or snap binary toggles (`Assembled ↔ Exploded`, `2D ↔ 3D`, `Grid ↔ Index`).
5. **Non-Obvious Production Traps (Distilled from Real Builds):**
   - **Windows `MinAnimate=0`:** Never blanket-kill UX with `animation-duration: 0.01ms !important` or freeze hover lifts under `prefers-reduced-motion: reduce`; calm loops/parallax instead.
   - **Touchscreen Laptops:** Gate custom cursors/tilts with `@media (any-pointer: fine)` and ignore only `e.pointerType === "touch"`.
   - **SSR + Motion Hydration:** Never branch initial SSR inline `style` on `typeof window`, `Math.random()`, or client-divergent `useReducedMotion()`.
   - **3D / PBR / Lighting:** Weighted roughness `clamp(R_base + 0.20*D + 0.10*G - 0.10*O, 0, 1)`; Three.js r188+ clearcoat lives inside `#include <lights_physical_fragment>` (not `clearcoat_roughnessmap_fragment`); rotate HDRI window azimuth + verify with a Chrome Test Sphere; use `RectAreaLight` for emissive walls; keep practical `PointLight` shadowless; high bloom threshold (`≥1.4–1.8`); `MirroredRepeatWrapping` on non-repeating textures.
   - **Iterative Tuning:** For complex 3D/visual apps, offer a collapsible **Dev Studio Panel** (live lights/HDRI/roughness + Viewport Mode + JSON export) and **UI Eyedropper** picker exporting exact DOM/style change prompts.
6. **Hard Anti-Slop Gates:** Zero decorative status dots (`•` in kickers/Cart/brand), zero gratuitous `01/02/03` labels on unordered cards, zero nested wireframe border soup (max depth 1), zero RGB neon soup, zero `:hover` box outlines (keep `:focus-visible`), zero blanket `overflow-x: hidden`, zero offscreen drawer shadow leaks, zero `<150ms` hover snaps.
7. **Static Audit + Live Visual Verification:**
   ```bash
   python ui-craft/tools/ui_catalog.py check-slop <src_dir>
   python ui-craft/tools/ui_catalog.py audit-live <url_or_html> --out-dir audit_shots
   ```
   `audit-live` captures desktop (`1440×900`), mobile (`390×844`), 1:1 PIL crops (`crop_header`, `crop_hero`, `crop_mobile_fold`), console/WebGL errors, overflow, focus ring visibility, and frame timing (`rAF`). **Hard gate:** run `audit-live` and require `mobile_overflow_px === 0` (plus `desktop_overflow_px === 0`) before finishing — static `check-slop` alone does not catch fluid-heading overflow. Check mid-morph frames (~180ms after click) for menus/drawers.

## 2. File Map

- `TOOLS.md` — Exact CLI cheat sheet, token-budget flags, inbox encoding, benchmarks.
- `references/style_blueprints.json` — 21 zero-image style blueprints visually encoded from 169 references (`feel`, `signature_composition`, `must_have_features`, `look_landmarks`, `sub_variants`, `anti_patterns`) + 1 anti-pattern caution archetype (`caution-generic-ai-slop`).
- `references/STYLE_GUIDE.md` — Compact zero-image overview index table across all 21 styles.
- `catalog/` — `styles.json` (21 core + legacy aliases), `interactions.json` (40 + 14 recipes), `3d_and_dev_craft.json` (13 lessons), `libraries.json` (23), `scales_and_rules.json`, `archives.json`.
- `UX FEEL.txt` — 58 numbered UX & animation principles (indexed atomically by RAG).
- `benchmarks/` — Reproducible token, retrieval, and `check-slop` proofs (`tools/benchmark_v4.py`).
