#!/usr/bin/env python3
"""
ui_catalog.py — Compact agent-native RAG, design brief & anti-slop CLI for ui-craft v4.0.0.

Prefer `rag` first so agents pull only the exact styles, UX principles, interactions,
3D/PBR/dev-tooling patterns, and cross-stack libraries needed within a strict token budget.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent
CATALOG_DIR = ROOT / "catalog"
BLUEPRINTS_PATH = ROOT / "references" / "style_blueprints.json"
REF_ENCODER = TOOLS_DIR / "ref_encoder.py"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from rag_engine import parse_ux_principles, rag_query  # noqa: E402


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def score_match(text_blob: str, tokens: list[str]) -> int:
    """Legacy v3 substring matcher retained strictly for baseline comparison in benchmarks."""
    blob = text_blob.lower()
    score = 0
    for tok in tokens:
        if not tok:
            continue
        if tok in blob:
            score += 3 if re.search(rf"\b{re.escape(tok)}\b", blob) else 1
    return score


def tokenize(query: str) -> list[str]:
    return [t for t in re.split(r"[\s,/|+-]+", query.lower().strip()) if len(t) >= 2]


def cmd_rag(args: argparse.Namespace) -> int:
    types = [t.strip() for t in args.types.split(",") if t.strip()] if args.types else None
    res = rag_query(
        query_text=args.query,
        top_k=args.top_k,
        budget_tokens=args.budget_tokens,
        stack=args.stack,
        types=types,
    )
    if args.format == "json":
        payload = {k: v for k, v in res.items() if k != "markdown"}
        print(json.dumps(payload, indent=2))
    else:
        print(res["markdown"])
        print(
            f"\n---\n_rag: {res['returned_count']}/{res['matched_docs']} matched "
            f"({res['corpus_docs']} indexed) · ~{res['tokens_est']}/{res['budget_tokens']} tokens_"
        )
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    kind = args.kind.lower()
    target_id = args.id.lower() if args.id else None

    if kind == "ux":
        items = parse_ux_principles()
    elif kind == "archives":
        data = load_json(CATALOG_DIR / "archives.json")
        items = data.get("design_archives", []) + data.get("motion_and_craft_refs", [])
    else:
        mapping = {
            "styles": (CATALOG_DIR / "styles.json", "styles"),
            "blueprints": (BLUEPRINTS_PATH, "blueprints"),
            "libraries": (CATALOG_DIR / "libraries.json", "libraries"),
            "interactions": (CATALOG_DIR / "interactions.json", "patterns"),
            "recipes": (CATALOG_DIR / "interactions.json", "signature_recipes"),
            "3d-craft": (CATALOG_DIR / "3d_and_dev_craft.json", "patterns"),
            "scales": (CATALOG_DIR / "scales_and_rules.json", "modular_type_scales"),
            "laws": (CATALOG_DIR / "scales_and_rules.json", "ux_laws"),
            "ratios": (CATALOG_DIR / "scales_and_rules.json", "aspect_ratios"),
            "gates": (CATALOG_DIR / "scales_and_rules.json", "anti_slop_gates"),
        }
        if kind not in mapping:
            sys.stderr.write(f"Unknown kind '{kind}'. Choose from: {', '.join(list(mapping) + ['ux', 'archives'])}\n")
            return 1
        path, key = mapping[kind]
        items = load_json(path).get(key, [])

    if target_id:
        for item in items:
            if isinstance(item, dict) and str(item.get("id", "")).lower() == target_id:
                print(json.dumps(item, indent=2))
                return 0
        sys.stderr.write(f"Not found: {kind}/{target_id}\n")
        return 1

    if args.compact and items and isinstance(items[0], dict):
        summary = [
            {
                k: item.get(k)
                for k in ("id", "name", "title", "category", "ratio", "best_for", "stack", "encoding_source")
                if k in item
            }
            for item in items
        ]
        print(json.dumps(summary, indent=2))
    else:
        print(json.dumps(items, indent=2))
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    # Delegate search cleanly to the upgraded BM25 RAG engine
    res = rag_query(query_text=args.query, top_k=10, budget_tokens=1800)
    print(
        json.dumps(
            {
                "query": res["query"],
                "tokens_est": res["tokens_est"],
                "results": [
                    {"id": c["id"], "type": c["type"], "title": c["title"], "score": c["score"]}
                    for c in res["chunks"]
                ],
            },
            indent=2,
        )
    )
    return 0


def cmd_recommend(args: argparse.Namespace) -> int:
    domain_toks = tokenize(args.domain or "")
    mood_toks = tokenize(args.mood or "")
    stack = (args.stack or "web").lower()
    mode = (getattr(args, "mode", None) or "restrained").lower()
    all_toks = domain_toks + mood_toks
    full_q = f"{args.domain} {args.mood} {args.style}".strip()

    if mode == "auto" and any(
        k in all_toks
        for k in ("wow", "showcase", "eye-candy", "stunning", "flagship", "launch", "reactive", "cinematic", "interactive", "3d", "shader", "motion", "impressive", "webgl")
    ):
        mode = "showcase"
    elif mode not in ("restrained", "showcase"):
        mode = "restrained"

    styles = load_json(CATALOG_DIR / "styles.json").get("styles", [])
    forced_style = (getattr(args, "style", None) or "").lower().strip()
    wants_dark = any(
        k in all_toks
        for k in ("dark", "obsidian", "cyber", "cyberpunk", "nocturnal", "neon", "gaming", "blueprint", "night", "terminal", "scifi", "sci-fi", "space", "orbital", "cinema", "gothic")
    )
    ranked_styles = []
    for s in styles:
        blob_best = " ".join(s.get("best_for", []))
        blob_mood = " ".join(s.get("mood", [])) + " " + " ".join(s.get("aliases", [])) + " " + s.get("name", "")
        sc = score_match(blob_best, domain_toks) * 2 + score_match(blob_mood, mood_toks) * 2 + score_match(blob_best + " " + blob_mood, all_toks)
        if forced_style and (s["id"] == forced_style or forced_style in [a.lower() for a in s.get("aliases", [])]):
            sc += 100
        if s["id"] in ("graphic-realism", "cyberpunk", "dark-mode-ui", "gothic") and not wants_dark:
            sc -= 8
        if s["id"] == "braun-industrial" and not wants_dark and any(k in all_toks for k in ("audio", "hardware", "desk", "industrial", "speaker", "headphone", "appliance", "camera", "tactile")):
            sc += 6
        ranked_styles.append((sc, s))
    ranked_styles.sort(key=lambda t: t[0], reverse=True)

    primary = ranked_styles[0][1]
    secondary = ranked_styles[1][1] if len(ranked_styles) > 1 and ranked_styles[1][0] > 0 else None

    blueprints = {b["id"]: b for b in load_json(BLUEPRINTS_PATH).get("blueprints", []) if "id" in b}
    primary_bp = blueprints.get(primary["id"], {})

    libs = load_json(CATALOG_DIR / "libraries.json").get("libraries", [])
    stack_alias = {
        "html": ["html", "css", "js", "web"],
        "js": ["js", "web", "html"],
        "node": ["web", "js", "react", "html"],
        "react": ["react", "js", "web"],
        "web": ["web", "react", "js", "html"],
        "python": ["python", "desktop", "web", "tui"],
        "csharp": ["csharp", "dotnet", "desktop", "unity"],
    }.get(stack, [stack, "web"])
    picked_libs = []
    seen_cats: dict[str, int] = {}
    for lib in libs:
        if not any(st in lib.get("stack", []) for st in stack_alias):
            continue
        cat = lib.get("category", "other")
        if seen_cats.get(cat, 0) >= (2 if cat in ("components", "motion") else 1):
            continue
        seen_cats[cat] = seen_cats.get(cat, 0) + 1
        picked_libs.append({"id": lib["id"], "name": lib["name"], "category": cat, "license": lib["license"], "use_for": lib["use_for"]})

    inter_data = load_json(CATALOG_DIR / "interactions.json")
    all_recipes = inter_data.get("signature_recipes", [])
    if mode == "showcase":
        showcase_recipes = [r for r in all_recipes if r.get("mode") == "showcase"]
        fit_showcase = [r for r in showcase_recipes if primary["id"] in r.get("style_fit", [])]
        signature = (fit_showcase or showcase_recipes)[:2]
        preferred_ids = ["magnetic-button", "tab-pill-glide", "shared-element-transition", "drawer-edge-snap", "copy-to-check-morph", "scroll-reading-progress", "cursor-spotlight"]
        pat_limit = 5
    else:
        recipes = [r for r in all_recipes if primary["id"] in r.get("style_fit", []) and r.get("mode") != "showcase"]
        signature = [recipes[0]] if recipes else [all_recipes[0]]
        preferred_ids = ["tab-pill-glide", "field-validation-trace", "drawer-edge-snap", "caption-anchored-zoom", "copy-to-check-morph", "button-to-progress", "text-line-curtain"]
        pat_limit = 3
    picked_pats = [
        {"id": p["id"], "name": p["name"], "purpose": p["purpose"], "reduced_motion": p["reduced_motion"]}
        for p in inter_data.get("patterns", [])
        if p["id"] in preferred_ids
    ][:pat_limit]

    scales_data = load_json(CATALOG_DIR / "scales_and_rules.json")
    scale_choice = scales_data.get("modular_type_scales", [])[1]
    if any(k in all_toks for k in ("luxury", "editorial", "fashion", "museum", "poster", "library")):
        scale_choice = scales_data.get("modular_type_scales", [])[3]
    elif any(k in all_toks for k in ("dashboard", "dense", "admin", "ide", "form", "utility")):
        scale_choice = scales_data.get("modular_type_scales", [])[0]
    elif any(k in all_toks for k in ("hardware", "audio", "industrial", "swiss", "cyberpunk")):
        scale_choice = scales_data.get("modular_type_scales", [])[2]

    # Pull focused UX principles + optional 3D/dev craft via RAG (zero ASCII bloat!)
    ux_hits = rag_query(full_q or "layout hierarchy feedback motion", top_k=3, budget_tokens=450, types=["ux_principle"])["chunks"]
    needs_3d = any(k in all_toks for k in ("3d", "webgl", "three", "threejs", "pbr", "marble", "hdri", "lighting", "shader", "bloom", "dev", "panel", "eyedropper", "shadow"))
    craft_hits = (
        rag_query(full_q, top_k=3, budget_tokens=500, types=["craft_3d_dev"])["chunks"]
        if needs_3d
        else []
    )

    brief = {
        "version": "4.0.0",
        "input": {"domain": args.domain, "mood": args.mood, "stack": stack, "mode": mode},
        "style_direction": {
            "primary": {k: primary[k] for k in ("id", "name", "starter_palette", "type_pairing", "surface", "motion", "avoid", "stack_notes")},
            "secondary_influence": secondary["id"] if secondary else None,
            "blueprint": {
                k: primary_bp.get(k)
                for k in ("encoding_source", "feel", "must_have_features", "look_landmarks", "palette_architecture", "anti_patterns")
                if k in primary_bp
            },
        },
        "type_scale": scale_choice,
        "recommended_libraries": picked_libs,
        "signature_recipes": signature,
        "supporting_interactions": picked_pats,
        "matched_ux_principles": [{"id": c["id"], "title": c["title"]} for c in ux_hits],
        "matched_3d_dev_craft": [{"id": c["id"], "title": c["title"]} for c in craft_hits],
        "anti_slop_gates": scales_data.get("anti_slop_gates", []),
    }
    print(json.dumps(brief, indent=2))
    return 0


def cmd_palette(args: argparse.Namespace) -> int:
    img_path = Path(args.image).resolve()
    if not img_path.exists():
        sys.stderr.write(f"Image not found: {img_path}\n")
        return 1
    proc = subprocess.run(
        [sys.executable, str(REF_ENCODER), "--input", str(img_path), "--id", "palette-probe", "--stdout-only"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr or proc.stdout)
        return proc.returncode
    raw = proc.stdout
    data = json.loads(raw[raw.find("{"):])
    print(json.dumps({"source": str(img_path), "derived_tokens_hint": data["derived_tokens_hint"], "palette": data["palette"], "tone_class": data["metrics"]["tone_class"]}, indent=2))
    return 0


def cmd_scale(args: argparse.Namespace) -> int:
    scales = load_json(CATALOG_DIR / "scales_and_rules.json").get("modular_type_scales", [])
    ratio = None
    name = str(args.ratio)
    try:
        ratio = float(args.ratio)
        match = next((s for s in scales if abs(s["ratio"] - ratio) < 0.01), None)
        if match:
            name = match["name"]
    except ValueError:
        match = next((s for s in scales if s["id"] == args.ratio.lower()), None)
        if not match:
            sys.stderr.write(f"Unknown scale ratio '{args.ratio}'. Use numeric (e.g. 1.333) or id ({', '.join(s['id'] for s in scales)}).\n")
            return 1
        ratio = match["ratio"]
        name = match["name"]

    base = args.base
    steps = {
        "caption": round(base * (ratio ** -1), 2),
        "body": round(base, 2),
        "h3": round(base * (ratio ** 1), 2),
        "h2": round(base * (ratio ** 2), 2),
        "h1": round(base * (ratio ** 3), 2),
        "display": round(base * (ratio ** 4), 2),
    }
    fmt = args.format.lower()
    if fmt == "json":
        print(json.dumps({"scale": name, "ratio": ratio, "base_px": base, "tokens_px": steps}, indent=2))
    elif fmt == "css":
        lines = [f"/* Modular scale: {name} ({ratio}) from {base}px */", ":root {"]
        for k, v in steps.items():
            lines.append(f"  --font-{k}: {round(v / 16.0, 4)}rem; /* {v}px */")
        lines.append(f"  --font-display-fluid: clamp({round(steps['h2'] / 16.0, 3)}rem, 4.5vw, {round(steps['display'] / 16.0, 3)}rem);")
        lines.append("}")
        print("\n".join(lines))
    elif fmt == "xaml":
        lines = [f"<!-- Modular scale: {name} ({ratio}) from {base}px -->", "<ResourceDictionary>"]
        for k, v in steps.items():
            lines.append(f'  <x:Double x:Key="FontSize.{k.capitalize()}">{v}</x:Double>')
        lines.append("</ResourceDictionary>")
        print("\n".join(lines))
    elif fmt == "qt":
        lines = [f"/* Qt QSS modular scale: {name} ({ratio}) from {base}px */"]
        for k, v in steps.items():
            lines.append(f".type-{k} {{ font-size: {int(round(v))}px; }}")
        print("\n".join(lines))
    return 0


def cmd_encode_ref(args: argparse.Namespace) -> int:
    return subprocess.run([sys.executable, str(REF_ENCODER)] + args.extra).returncode


SLOP_RULES = [
    ("fake-hex-telemetry", "warning", re.compile(r"\b0x[0-9A-Fa-f]{4}\b|\b(?:BUS|NODE|LINK|CORE)\s*//\s*(?:LOCKED|SYNC|ONLINE|ACTIVE)\b")),
    ("purple-pink-gradient-default", "warning", re.compile(r"linear-gradient\([^)]*(?:#7c3aed|#8b5cf6|#a855f7|#ec4899|indigo-\d+|purple-\d+)", re.I)),
    ("rgb-neon-soup", "warning", re.compile(r"(?:#00f0ff|#0ff\b|#ff00ff|#f0f\b|#fcee0a|#00ffff)", re.I)),
    ("blanket-overflow-x-hidden", "warning", re.compile(r"(?:html|body)[^{]*\{[^}]*overflow-x\s*:\s*hidden", re.S | re.I)),
    ("outline-none-without-visible", "error", re.compile(r"\{[^}]*outline\s*:\s*(?:none|0)\b[^}]*\}", re.I)),
    ("decorative-sparkle-orb", "warning", re.compile(r"sparkle[-_]?(?:orb|dot|glow)|glow[-_]?dot|cursor[-_]?halo", re.I)),
    ("standalone-motion-pill", "info", re.compile(r"motion[-_]?pill|toggle\s+motion", re.I)),
    ("lorem-ipsum-copy", "error", re.compile(r"\blorem ipsum\b", re.I)),
    ("generic-placeholder-brand", "info", re.compile(r"\b(?:Acme Corp|John Doe|foo@bar\.com)\b", re.I)),
    ("hardcoded-100vh-only", "info", re.compile(r"min-height\s*:\s*100vh\s*;(?!\s*min-height\s*:\s*100svh)", re.I)),
    ("global-reduced-motion-kill", "warning", re.compile(r"animation-duration\s*:\s*0\.01ms\s*!important", re.I)),
    ("decorative-status-dot", "warning", re.compile(r"(?:class=[\"'][^\"']*(?:status|eyebrow|kicker|live|pulse|queue|badge|nav|signal)[-_a-z]*(?:dot|pip)\b[^\"']*[\"'])|(?:\.(?:status|eyebrow|kicker|live|pulse|queue|badge|nav|signal)[-_a-z]*(?:dot|pip)\b[^{]*\{[^}]*border-radius\s*:\s*50%)", re.I | re.S)),
    ("header-dot-before-pseudo", "warning", re.compile(r"\.(?:eyebrow|kicker|queue|brand)[^{]*::before\s*\{[^}]*border-radius\s*:\s*50%", re.I | re.S)),
    ("logo-adjacent-meta-noise", "warning", re.compile(r"<(?:a|div|span)[^>]*class=[\"'][^\"']*(?:brand|logo)[^\"']*[\"'][^>]*>(?:(?!</(?:a|div|span)>).){0,260}\b[A-Z]{2,3}\s*/\s*[A-Z]{2,3}\b", re.I | re.S)),
    ("snappy-hover-duration", "info", re.compile(r"transition(?:-duration)?\s*:[^;}{]*\b(?:0?\.(?:0[5-9]|1[0-3])s|(?:[5-9]\d|1[0-3]\d)ms)\b", re.I)),
    ("hover-outline-clutter", "warning", re.compile(r":hover\s*\{[^}]*\boutline\s*:\s*(?!none|0\b)[^;]+;", re.I | re.S)),
    ("instant-scroll-jump", "info", re.compile(r"window\.scrollTo\(\s*0\s*,\s*[^,)]+\s*\)", re.I)),
    # v4 rules distilled from real Library of Babel production bugs
    ("threejs-dead-clearcoat-chunk", "error", re.compile(r"#include\s*<clearcoat_roughnessmap_fragment>")),
    ("threejs-pointlight-shadow-stall", "warning", re.compile(r"PointLight\([^;]{0,160}\);\s*[^}]{0,200}\.castShadow\s*=\s*true|new\s+(?:THREE\.)?PointLight\([^)]{0,120}\)[^;]{0,40}\.castShadow\s*=\s*true", re.S)),
    ("reduced-motion-hover-kill", "warning", re.compile(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{(?:[^{}]|\{[^{}]*\}){0,800}:hover\s*\{[^}]*transform\s*:\s*none", re.I | re.S)),
    ("pointer-fine-laptop-trap", "info", re.compile(r"@media\s*\(\s*pointer\s*:\s*fine\s*\)", re.I)),
    ("ssr-window-hydration-risk", "warning", re.compile(r"style\s*=\s*\{\{[^}]{0,180}typeof\s+window\s*!==?\s*['\"]undefined['\"]", re.S)),
    ("use-reduced-motion-hydration-trap", "info", re.compile(r"\buseReducedMotion\s*\(\s*\)\s*\?", re.S)),
    ("unanchored-instant-modal", "info", re.compile(r"display\s*:\s*isOpen\s*\?\s*['\"](?:block|flex|grid)['\"]\s*:\s*['\"]none['\"]", re.S)),
]

SCAN_EXTS = {".html", ".htm", ".css", ".scss", ".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".py", ".qml", ".xaml", ".cs", ".uss"}
SKIP_DIRS = {"node_modules", ".git", "dist", "dist-atelier", "build", "__pycache__", ".venv", "ui-craft", "ui-craft-ref-inbox", "UI re-touch skill", ".next"}


def audit_target(target_path: Path) -> dict[str, Any]:
    target = target_path.resolve()
    files: list[Path] = []
    if target.is_file():
        files = [target]
    else:
        for p in target.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in SCAN_EXTS:
                continue
            if any(part in SKIP_DIRS for part in p.parts):
                continue
            files.append(p)

    findings = []
    has_focus_visible = False
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if ":focus-visible" in text:
            has_focus_visible = True
        for rule_id, severity, pattern in SLOP_RULES:
            for m in pattern.finditer(text):
                raw_match = m.group(0)
                if rule_id == "outline-none-without-visible":
                    if re.search(r"(?:box-shadow|border-color|border-bottom-color)\s*:", raw_match, re.I):
                        continue
                    snippet = "outline: none (no replacement focus cue in rule)"
                else:
                    snippet = raw_match.replace("\n", " ")[:110]
                line_no = text.count("\n", 0, m.start()) + 1
                findings.append(
                    {
                        "rule": rule_id,
                        "severity": severity,
                        "file": str(f.relative_to(target) if target.is_dir() else f.name).replace("\\", "/"),
                        "line": line_no,
                        "snippet": snippet,
                    }
                )

    web_files = [f for f in files if f.suffix.lower() in {".css", ".html", ".htm", ".scss"}]
    if web_files and not has_focus_visible:
        findings.append(
            {
                "rule": "missing-focus-visible",
                "severity": "warning",
                "file": ".",
                "line": 0,
                "snippet": "No :focus-visible styling found across scanned web stylesheets/HTML.",
            }
        )

    for cf in [f for f in files if f.suffix.lower() in {".css", ".scss"}]:
        try:
            ctext = cf.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        border_hits = len(re.findall(r"\bborder(?:-(?:top|right|bottom|left))?\s*:\s*1px\s+solid\b", ctext, re.I))
        blocks = max(1, ctext.count("{"))
        ratio = border_hits / blocks
        if border_hits >= 50 and ratio >= 0.20:
            findings.append(
                {
                    "rule": "excessive-border-density",
                    "severity": "warning",
                    "file": str(cf.relative_to(target) if target.is_dir() else cf.name).replace("\\", "/"),
                    "line": 1,
                    "snippet": f"{border_hits} 1px-solid borders across {blocks} CSS rules ({ratio:.2f}/rule) — risk of wireframe soup.",
                }
            )
        for blk in re.findall(r"\.drawer\s*\{([^}]*)\}", ctext, re.S | re.I):
            if "box-shadow" in blk.lower() and "visibility" not in blk.lower():
                if not re.search(r"\.drawer\[hidden\][^{]*\{[^}]*display\s*:\s*none", ctext, re.I | re.S) and not re.search(r"\.drawer\.is-open[^{]*\{[^}]*box-shadow", ctext, re.I | re.S):
                    findings.append(
                        {
                            "rule": "offscreen-drawer-shadow-leak",
                            "severity": "warning",
                            "file": str(cf.relative_to(target) if target.is_dir() else cf.name).replace("\\", "/"),
                            "line": 1,
                            "snippet": ".drawer sets box-shadow permanently without [hidden]{display:none} or visibility:hidden.",
                        }
                    )

    for hf in [f for f in files if f.suffix.lower() in {".html", ".htm", ".jsx", ".tsx"}]:
        try:
            htext = hf.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        nums = re.findall(r">\s*(0[1-4])\s*(?:</|[·/])", htext)
        if {"01", "02", "03"}.issubset(set(nums)):
            findings.append(
                {
                    "rule": "gratuitous-numbered-features",
                    "severity": "warning",
                    "file": str(hf.relative_to(target) if target.is_dir() else hf.name).replace("\\", "/"),
                    "line": 1,
                    "snippet": f"Found decorative 01/02/03 numbering ({', '.join(sorted(set(nums)))}) — remove unless strictly sequential.",
                }
            )

    counts = {"error": 0, "warning": 0, "info": 0}
    for item in findings:
        counts[item["severity"]] = counts.get(item["severity"], 0) + 1

    return {
        "target": str(target),
        "files_scanned": len(files),
        "summary": counts,
        "clean": counts["error"] == 0 and counts["warning"] == 0,
        "findings": findings,
    }


def cmd_check_slop(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if not target.exists():
        sys.stderr.write(f"Target not found: {target}\n")
        return 1
    report = audit_target(target)
    print(json.dumps(report, indent=2))
    return 0 if report["summary"]["error"] == 0 else 2


def cmd_audit_live(args: argparse.Namespace) -> int:
    script = TOOLS_DIR / "visual_audit.py"
    cmd = [sys.executable, str(script), args.target, "--out-dir", args.out_dir, "--scroll", str(args.scroll), "--wait-ms", str(args.wait_ms)]
    return subprocess.run(cmd).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="ui-craft v4.0.0 BM25 RAG & anti-slop CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rag = sub.add_parser("rag", help="Token-budgeted BM25 RAG retrieval across styles, 58 UX principles, interactions, 3D/dev craft & libraries")
    p_rag.add_argument("query", help="Natural-language task, symptom, or style query")
    p_rag.add_argument("--budget-tokens", type=int, default=1200)
    p_rag.add_argument("--top-k", type=int, default=8)
    p_rag.add_argument("--stack", default="", help="Optional stack filter (web|react|nextjs|html|js|python|csharp|unity)")
    p_rag.add_argument("--types", default="", help="Comma-separated chunk types: style,ux_principle,interaction,craft_3d_dev,library,rule")
    p_rag.add_argument("--format", choices=["md", "json"], default="md")
    p_rag.set_defaults(func=cmd_rag)

    p_show = sub.add_parser("show", help="Show catalog section or single item by id")
    p_show.add_argument("kind")
    p_show.add_argument("id", nargs="?")
    p_show.add_argument("--compact", action="store_true")
    p_show.set_defaults(func=cmd_show)

    p_search = sub.add_parser("search", help="BM25 ranked compact ID search")
    p_search.add_argument("query")
    p_search.set_defaults(func=cmd_search)

    p_rec = sub.add_parser("recommend", help="Generate a tight, coherent design brief for a task")
    p_rec.add_argument("--domain", default="")
    p_rec.add_argument("--mood", default="")
    p_rec.add_argument("--stack", default="web")
    p_rec.add_argument("--mode", default="auto", choices=["auto", "restrained", "showcase"])
    p_rec.add_argument("--style", default="")
    p_rec.set_defaults(func=cmd_recommend)

    p_pal = sub.add_parser("palette", help="Extract product-grounded palette tokens from an image without saving copies")
    p_pal.add_argument("--from", dest="image", required=True)
    p_pal.set_defaults(func=cmd_palette)

    p_scale = sub.add_parser("scale", help="Generate accurate modular type scale tokens")
    p_scale.add_argument("--ratio", default="1.25")
    p_scale.add_argument("--base", type=float, default=16.0)
    p_scale.add_argument("--format", choices=["css", "json", "xaml", "qt"], default="css")
    p_scale.set_defaults(func=cmd_scale)

    p_enc = sub.add_parser("encode-ref", help="Pass arguments straight through to ref_encoder.py (zero-image default)")
    p_enc.add_argument("extra", nargs=argparse.REMAINDER)
    p_enc.set_defaults(func=cmd_encode_ref)

    p_slop = sub.add_parser("check-slop", help="Audit source files for AI-slop, accessibility & v4 3D/motion/SSR traps")
    p_slop.add_argument("path")
    p_slop.set_defaults(func=cmd_check_slop)

    p_live = sub.add_parser("audit-live", help="Run live Playwright + PIL 1:1 crop visual & runtime audit")
    p_live.add_argument("target", help="URL or local .html path")
    p_live.add_argument("--out-dir", default="audit_shots")
    p_live.add_argument("--scroll", type=int, default=0)
    p_live.add_argument("--wait-ms", type=int, default=900)
    p_live.set_defaults(func=cmd_audit_live)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
