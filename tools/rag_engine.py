#!/usr/bin/env python3
"""
rag_engine.py — Zero-dependency Okapi BM25 + field-weighted RAG retriever for ui-craft v4.0.0.

Indexes all atomic knowledge units across ui-craft:
  - style        (20 styles merged with zero-image blueprints from references/style_blueprints.json)
  - ux_principle (all 58 UX & animation principles parsed dynamically from UX FEEL.txt)
  - interaction  (40 patterns + 14 signature recipes from catalog/interactions.json)
  - craft_3d_dev (13 production 3D/PBR/lighting/Dev-Studio/compatibility lessons)
  - library      (23 cross-stack libraries)
  - rule         (modular scales, UX laws, budgets, and anti-slop gates)

Packs top-matching chunks strictly inside --budget-tokens so AI agents pull only
the exact high-signal guidance needed per task instead of loading the entire skill.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
CATALOG_DIR = ROOT / "catalog"
BLUEPRINTS_PATH = ROOT / "references" / "style_blueprints.json"
UX_FEEL_PATH = ROOT / "UX FEEL.txt"

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "your", "when",
    "what", "where", "which", "about", "there", "their", "them", "then", "than",
    "have", "has", "had", "been", "being", "will", "would", "could", "should",
    "make", "made", "need", "needs", "want", "wants", "also", "more", "some",
    "very", "just", "only", "over", "under", "like", "how", "use", "using",
    "used", "are", "was", "were", "but", "not", "can", "all", "any", "one",
    "two", "new", "its", "our", "out", "off", "you", "does", "don", "dont",
}

# Compact domain synonym map so symptom-based / paraphrased prompts retrieve the right rule.
SYNONYM_GROUPS: list[set[str]] = [
    {"modal", "dialog", "drawer", "popover", "sheet", "menu", "overlay", "panel"},
    {"pbr", "roughness", "marble", "stone", "cornice", "specular", "glare", "reflection", "matte", "imperfections"},
    {"clearcoat", "onbeforecompile", "glsl", "shader", "chunk", "r188", "threejs"},
    {"hdri", "environment", "pmrem", "cubemap", "rgbeloader", "hdrloader", "azimuth", "sphere"},
    {"arealight", "rectarealight", "backlight", "emission", "emissive", "hotspot", "gi"},
    {"shadow", "castshadow", "pointlight", "candle", "flicker", "fps", "lag", "stall", "slow", "freeze"},
    {"drawcall", "triangle", "lod", "instancing", "performance", "optimize", "optimization", "budget", "cache"},
    {"uv", "texel", "seam", "stretched", "grain", "fluted", "pillar", "repeat", "wrapping"},
    {"bloom", "beading", "halo", "metallic", "brass", "trim", "aliasing", "msaa"},
    {"eyedropper", "picker", "inspector", "selector", "feedback", "viewport", "gizmo", "slider"},
    {"windows", "minanimate", "reduced", "motion", "frozen", "static", "hover", "cursor", "touchscreen", "laptop", "pointer"},
    {"hydration", "ssr", "nextjs", "mismatch", "window"},
    {"undo", "delete", "destructive", "confirm", "snackbar", "toast", "reversible"},
    {"form", "input", "validation", "error", "blur", "inline", "password"},
    {"loading", "spinner", "skeleton", "progress", "wait", "latency", "async", "cls"},
    {"glass", "frosted", "blur", "translucent", "backdrop", "spatial", "visionos"},
    {"terminal", "crt", "ascii", "cli", "tui", "pixel", "phosphor", "monospace"},
    {"sketch", "handdrawn", "whiteboard", "wireframe", "doodle", "diagram", "draft"},
    {"dark", "obsidian", "nocturnal", "night", "devtool", "workbench"},
    {"classical", "roman", "greek", "column", "monumental", "museum", "library"},
    {"gothic", "victorian", "engraved", "manuscript", "book", "leather", "archival"},
    {"drag", "swipe", "flick", "fling", "inertia", "momentum", "rubber", "carousel", "snap"},
    {"copy", "clipboard", "checkmark", "morph", "button"},
    {"transition", "animate", "animation", "easing", "bezier", "spring", "teleport", "origin", "anchor"},
]

_SYN_LOOKUP: dict[str, set[str]] = {}
for grp in SYNONYM_GROUPS:
    for term in grp:
        _SYN_LOOKUP.setdefault(term, set()).update(grp - {term})


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _stem(tok: str) -> str:
    if len(tok) <= 3:
        return tok
    for suf in ("ations", "ation", "ments", "ment", "ness", "ings", "ing", "ies", "ied", "ers", "ed", "es", "s"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 3:
            if suf in ("ies", "ied"):
                return tok[: -len(suf)] + "y"
            return tok[: -len(suf)]
    return tok


def tokenize(text: str, expand_synonyms: bool = False) -> list[str]:
    raw = re.findall(r"[a-z0-9][a-z0-9_-]*", text.lower())
    out: list[str] = []
    for r in raw:
        parts = [p for p in re.split(r"[-_]", r) if len(p) >= 2]
        candidates = [r] + parts if len(parts) > 1 else [r]
        for c in candidates:
            if len(c) < 2 or c in STOPWORDS:
                continue
            out.append(c)
            st = _stem(c)
            if st != c and len(st) >= 3 and st not in STOPWORDS:
                out.append(st)
    if expand_synonyms:
        extras: list[str] = []
        seen = set(out)
        for t in out:
            for syn in _SYN_LOOKUP.get(t, ()):
                if syn not in seen:
                    extras.append(syn)
                    seen.add(syn)
                    sst = _stem(syn)
                    if sst not in seen:
                        extras.append(sst)
                        seen.add(sst)
        # Weight original query terms higher by keeping them twice vs synonyms once.
        return out + out + extras
    return out


_BPE_RE = re.compile(
    r"'s|'t|'re|'ve|'m|'ll|'d|#[0-9a-fA-F]{3,8}|[0-9]+(?:\.[0-9]+)?|[a-zA-Z]+|[^\s\w]"
)

try:
    import tiktoken  # type: ignore
    _TIKTOKEN_ENC = tiktoken.get_encoding("cl100k_base")
    TOKEN_METHOD = "tiktoken:cl100k_base"
except Exception:
    _TIKTOKEN_ENC = None
    TOKEN_METHOD = "bpe-regex-subword"


def estimate_tokens(text: str) -> int:
    """Count tokens using tiktoken cl100k_base if installed, else deterministic BPE-aligned regex splitting."""
    if not text:
        return 0
    if _TIKTOKEN_ENC is not None:
        return max(1, len(_TIKTOKEN_ENC.encode(text)))
    total = 0
    for tok in _BPE_RE.findall(text):
        if len(tok) <= 6 or not tok.isalpha():
            # Hex codes, multi-digit numbers, and long non-alpha sequences cost ~1 token per 3-4 chars
            total += max(1, math.ceil(len(tok) / 3.5)) if len(tok) > 4 else 1
        else:
            # Long alpha words split into ~1.4-2.2 subword tokens in BPE
            total += max(1, math.ceil(len(tok) / 5.2))
    return max(1, total)


def _clip(text: str, max_chars: int) -> str:
    """Truncate strictly on sentence or word boundaries — never slice mid-word."""
    clean = " ".join(str(text).split())
    if len(clean) <= max_chars:
        return clean
    window = clean[:max_chars]
    # Prefer ending cleanly on a sentence/clause delimiter if past 55% of budget
    for sep in (". ", "; ", ") ", ", "):
        idx = window.rfind(sep)
        if idx >= int(max_chars * 0.55):
            return window[: idx + (1 if sep == ") " else 0)].rstrip(",; ") + "…"
    sp = window.rfind(" ")
    return (window[:sp] if sp > 0 else window).rstrip(",;:-—") + "…"


def parse_ux_principles(path: Path = UX_FEEL_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    raw = path.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n")
    pattern = re.compile(r"(?m)^\s*###\s+(\d+)\.\s+([^\n]+)\n(.*?)(?=^\s*###\s+\d+\.|^\s*##\s+|\Z)", re.S)
    results: list[dict[str, Any]] = []
    # Capture section headings for metadata
    section_map: dict[int, str] = {}
    current_sec = "General"
    for line in raw.splitlines():
        msec = re.match(r"^\s*##\s+(.+)$", line)
        if msec:
            current_sec = msec.group(1).strip()
        mnum = re.match(r"^\s*###\s+(\d+)\.\s+", line)
        if mnum:
            section_map[int(mnum.group(1))] = current_sec
    for m in pattern.finditer(raw):
        num = int(m.group(1))
        title = m.group(2).strip()
        body = " ".join(m.group(3).strip().split())
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        results.append(
            {
                "id": f"ux-{num:02d}-{slug}",
                "number": num,
                "title": title,
                "section": section_map.get(num, "General"),
                "body": body,
            }
        )
    return results


def build_corpus() -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []

    # 1. Styles merged with zero-image blueprints
    styles = _load_json(CATALOG_DIR / "styles.json").get("styles", [])
    bp_root = _load_json(BLUEPRINTS_PATH)
    blueprints = {
        b["id"]: b for b in bp_root.get("blueprints", []) if isinstance(b, dict) and "id" in b
    }
    for s in styles:
        sid = s["id"]
        bp = blueprints.get(sid, {})
        pal = s.get("starter_palette", {})
        pal_str = ", ".join(f"{k}:{v}" for k, v in list(pal.items())[:5])
        feel = ", ".join(bp.get("feel", s.get("mood", [])))
        comp = bp.get("signature_composition", "")
        must = "; ".join(bp.get("must_have_features", [])[:3])
        marks = "; ".join(bp.get("look_landmarks", [])[:3])
        surf = bp.get("surface_and_lighting", "")
        avoid = "; ".join(bp.get("anti_patterns", s.get("avoid", []))[:3])
        subv = "; ".join(sv.split("—")[0].split(":")[0].strip() for sv in bp.get("sub_variants", [])[:3])
        md = (
            f"### [style] {bp.get('name', s['name'])} (`{sid}`)\n"
            f"- Feel: {feel}\n"
            f"- Composition: {_clip(comp, 240)}\n"
            f"- Must-have: {must or s.get('surface', {}).get('border', '')}\n"
            f"- Landmarks: {marks or s.get('stack_notes', '')}\n"
            f"- Palette: {_clip(bp.get('palette_architecture', pal_str), 220)}\n"
            f"- Type: {_clip(bp.get('typography_rules', s.get('type_pairing', {}).get('display', '')), 190)}\n"
            f"- Motion: {_clip(bp.get('motion_signature', s.get('motion', {}).get('signature', '')), 170)}\n"
            f"- Sub-variants: {subv}\n"
            f"- Avoid: {avoid}"
        )
        docs.append(
            {
                "id": sid,
                "type": "style",
                "title": f"{bp.get('name', s['name'])} ({sid})",
                "stack": ["all"],
                "title_text": f"{sid} {s['name']} {bp.get('name', '')} {' '.join(s.get('aliases', []))}",
                "meta_text": f"{' '.join(s.get('mood', []))} {' '.join(s.get('best_for', []))} {' '.join(bp.get('feel', []))}",
                "body_text": f"{comp} {must} {marks} {bp.get('palette_architecture','')} {bp.get('typography_rules','')} {surf} {bp.get('motion_signature','')} {' '.join(bp.get('sub_variants', []))} {avoid} {s.get('stack_notes','')}",
                "markdown": md,
                "data": {"style": s, "blueprint": bp},
            }
        )

    # 1b. Anti-pattern caution blueprints
    for cb in bp_root.get("caution_blueprints", []):
        cid = cb["id"]
        tells = "; ".join(_clip(t, 115) for t in cb.get("recognizable_tells", [])[:5])
        fixes = "; ".join(_clip(f, 110) for f in cb.get("do_instead", [])[:4])
        md = (
            f"### [rule] ANTI-PATTERN: {cb.get('name', cid)} (`{cid}`)\n"
            f"- Fails: {_clip(cb.get('why_it_fails', ''), 200)}\n"
            f"- Tells: {tells}\n"
            f"- Do instead: {fixes}"
        )
        docs.append(
            {
                "id": cid,
                "type": "rule",
                "title": f"Anti-Pattern: {cb.get('name', cid)}",
                "stack": ["all"],
                "title_text": f"{cid} {cb.get('name', '')} ai slop anti pattern caution",
                "meta_text": "caution anti-pattern ai-slop slop neon glow glowing hologram avatar dashboard donut mic orb",
                "body_text": f"{cb.get('why_it_fails', '')} {' '.join(cb.get('recognizable_tells', []))} {' '.join(cb.get('do_instead', []))}",
                "markdown": md,
                "data": cb,
            }
        )

    # 2. All 58 UX Principles
    for ux in parse_ux_principles():
        summary = _clip(ux["body"], 420)
        md = f"### [ux_principle] #{ux['number']} {ux['title']} ({ux['section']})\n{summary}"
        docs.append(
            {
                "id": ux["id"],
                "type": "ux_principle",
                "title": f"UX #{ux['number']}: {ux['title']}",
                "stack": ["all"],
                "title_text": f"{ux['id']} {ux['title']}",
                "meta_text": ux["section"],
                "body_text": ux["body"],
                "markdown": md,
                "data": ux,
            }
        )

    # 3. Interactions & Signature Recipes
    inter = _load_json(CATALOG_DIR / "interactions.json")
    for p in inter.get("patterns", []):
        md = (
            f"### [interaction] {p['name']} (`{p['id']}` · {p['category']})\n"
            f"- Purpose: {p['purpose']} | Trigger: {p['trigger']} | Max/page: {p.get('max_per_page', 1)}\n"
            f"- Reduced-motion: {p['reduced_motion']} | Hints: {p.get('stack_hints', '')}"
        )
        docs.append(
            {
                "id": p["id"],
                "type": "interaction",
                "title": f"{p['name']} ({p['id']})",
                "stack": ["all"],
                "title_text": f"{p['id']} {p['name']}",
                "meta_text": f"{p['category']} {p.get('trigger','')}",
                "body_text": f"{p['purpose']} {p.get('avoid_when','')} {p.get('stack_hints','')}",
                "markdown": md,
                "data": p,
            }
        )
    for r in inter.get("signature_recipes", []):
        md = (
            f"### [interaction] Recipe: {r['name']} (`{r['id']}` · {r.get('mode','restrained')})\n"
            f"- Fits: {', '.join(r.get('style_fit', []))}\n"
            f"- {r['description']}\n"
            f"- Avoid: {r.get('avoid_when', '')}"
        )
        docs.append(
            {
                "id": f"recipe-{r['id']}",
                "type": "interaction",
                "title": f"Recipe: {r['name']}",
                "stack": ["all"],
                "title_text": f"{r['id']} {r['name']}",
                "meta_text": f"recipe {r.get('mode','')} {' '.join(r.get('style_fit',[]))}",
                "body_text": f"{r['description']} {r.get('avoid_when','')}",
                "markdown": md,
                "data": r,
            }
        )

    # 4. 3D, PBR, Lighting, Dev Studio & Compatibility Craft
    for c in _load_json(CATALOG_DIR / "3d_and_dev_craft.json").get("patterns", []):
        md = (
            f"### [craft_3d_dev] {c['title']} (`{c['id']}` · {c['category']})\n"
            f"- Symptoms: {'; '.join(c.get('symptoms', []))}\n"
            f"- Rule: {c['rule']}\n"
            f"- Hint: {c.get('code_hint', '')}"
        )
        docs.append(
            {
                "id": c["id"],
                "type": "craft_3d_dev",
                "title": c["title"],
                "stack": ["all"],
                "title_text": f"{c['id']} {c['title']}",
                "meta_text": f"{c['category']} {' '.join(c.get('tags', []))} {' '.join(c.get('symptoms', []))}",
                "body_text": f"{c['rule']} {c.get('code_hint', '')}",
                "markdown": md,
                "data": c,
            }
        )

    # 5. Cross-Stack Libraries
    for lib in _load_json(CATALOG_DIR / "libraries.json").get("libraries", []):
        stacks = [st.lower() for st in lib.get("stack", [])]
        md = f"### [library] {lib['name']} (`{lib['id']}` · {', '.join(stacks)} · {lib['license']})\n{lib['use_for']}"
        docs.append(
            {
                "id": f"lib-{lib['id']}",
                "type": "library",
                "title": f"{lib['name']} ({lib['category']})",
                "stack": stacks,
                "title_text": f"{lib['id']} {lib['name']}",
                "meta_text": f"{lib['category']} {' '.join(stacks)}",
                "body_text": f"{lib['use_for']} {lib['license']}",
                "markdown": md,
                "data": lib,
            }
        )

    # 6. Rules, Scales & Anti-Slop Gates
    sr = _load_json(CATALOG_DIR / "scales_and_rules.json")
    for k, v in sr.get("border_and_whitespace_budget", {}).items():
        if isinstance(v, str):
            md = f"### [rule] {k}\n{v}"
            docs.append(
                {
                    "id": f"rule-{k}",
                    "type": "rule",
                    "title": f"Rule: {k}",
                    "stack": ["all"],
                    "title_text": k.replace("_", " "),
                    "meta_text": "rule budget gate anti-slop",
                    "body_text": v,
                    "markdown": md,
                    "data": {"key": k, "value": v},
                }
            )
    scales_lines = [f"- `{s['id']}` ({s['ratio']}): {s['best_for']}" for s in sr.get("modular_type_scales", [])]
    if scales_lines:
        md = "### [rule] Modular Typography Scales\n" + "\n".join(scales_lines)
        docs.append(
            {
                "id": "rule-modular-type-scales",
                "type": "rule",
                "title": "Modular Typography Scales",
                "stack": ["all"],
                "title_text": "modular type scale typography ratio font size",
                "meta_text": "minor-third major-third perfect-fourth sqrt2 perfect-fifth golden-ratio",
                "body_text": " ".join(scales_lines),
                "markdown": md,
                "data": sr.get("modular_type_scales", []),
            }
        )

    return docs


class BM25Index:
    """Okapi BM25 index with explicit field boosting (title 3x, meta 2x, body 1x)."""

    def __init__(self, docs: list[dict[str, Any]], k1: float = 1.4, b: float = 0.35) -> None:
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.doc_tf: list[dict[str, float]] = []
        self.doc_len: list[float] = []
        df: dict[str, int] = {}

        for d in docs:
            tf: dict[str, float] = {}
            for text, weight in (
                (d["title_text"], 3.0),
                (d["meta_text"], 2.0),
                (d["body_text"], 1.0),
            ):
                for tok in tokenize(text, expand_synonyms=False):
                    tf[tok] = tf.get(tok, 0.0) + weight
            self.doc_tf.append(tf)
            self.doc_len.append(sum(tf.values()) or 1.0)
            for tok in tf:
                df[tok] = df.get(tok, 0) + 1

        self.N = max(1, len(docs))
        self.avgdl = sum(self.doc_len) / self.N
        self.idf = {
            tok: math.log(1.0 + (self.N - count + 0.5) / (count + 0.5))
            for tok, count in df.items()
        }

    def query(
        self,
        query_text: str,
        top_k: int = 8,
        budget_tokens: int = 1200,
        stack: str = "",
        types: list[str] | None = None,
        use_synonyms: bool = True,
    ) -> dict[str, Any]:
        q_tokens = tokenize(query_text, expand_synonyms=use_synonyms)
        if not q_tokens:
            return {"query": query_text, "chunks": [], "tokens_est": 0, "chars": 0, "words": 0}

        allowed_types = {t.strip().lower() for t in types if t.strip()} if types else None
        stack_norm = stack.strip().lower()
        stack_alias = {
            "html": {"html", "css", "js", "web", "all"},
            "js": {"js", "web", "html", "all"},
            "node": {"web", "js", "react", "html", "all"},
            "react": {"react", "nextjs", "tailwind", "js", "web", "webgl", "all"},
            "nextjs": {"react", "nextjs", "tailwind", "js", "web", "webgl", "all"},
            "web": {"web", "react", "js", "html", "css", "webgl", "all"},
            "python": {"python", "desktop", "tui", "web", "all"},
            "csharp": {"csharp", "dotnet", "windows", "desktop", "unity", "all"},
            "unity": {"unity", "csharp", "game", "all"},
        }.get(stack_norm, {stack_norm, "all"} if stack_norm else None)

        scored: list[tuple[float, dict[str, Any]]] = []
        for idx, doc in enumerate(self.docs):
            if allowed_types and doc["type"] not in allowed_types:
                continue
            if stack_alias and doc["type"] == "library":
                if not any(st in stack_alias for st in doc["stack"]):
                    continue
            tf = self.doc_tf[idx]
            dl = self.doc_len[idx]
            score = 0.0
            for qt in q_tokens:
                f = tf.get(qt, 0.0)
                if f <= 0.0:
                    continue
                idf = self.idf.get(qt, 0.0)
                score += idf * (f * (self.k1 + 1.0)) / (f + self.k1 * (1.0 - self.b + self.b * dl / self.avgdl))
            # Exact ID/title substring bonus for surgical lookup reliability
            ql = query_text.lower()
            if doc["id"].lower() in ql:
                score += 6.0
            if doc["type"] == "rule" and "anti-pattern" in doc["meta_text"] and ("slop" in ql or "anti" in ql or "avoid" in ql):
                score += 3.0
            if score > 0.0:
                scored.append((score, doc))

        scored.sort(key=lambda t: t[0], reverse=True)

        picked: list[dict[str, Any]] = []
        used_tokens = 0
        header = f"## UI Craft v4 RAG — \"{query_text}\"\n"
        used_tokens += estimate_tokens(header)

        for score, doc in scored:
            if len(picked) >= top_k:
                break
            chunk_tokens = estimate_tokens(doc["markdown"]) + 2
            if picked and used_tokens + chunk_tokens > budget_tokens:
                continue
            picked.append(
                {
                    "id": doc["id"],
                    "type": doc["type"],
                    "title": doc["title"],
                    "score": round(score, 3),
                    "tokens_est": chunk_tokens,
                    "markdown": doc["markdown"],
                }
            )
            used_tokens += chunk_tokens

        rendered = header + "\n" + "\n\n".join(c["markdown"] for c in picked)
        return {
            "query": query_text,
            "stack": stack_norm or "any",
            "budget_tokens": budget_tokens,
            "corpus_docs": len(self.docs),
            "matched_docs": len(scored),
            "returned_count": len(picked),
            "chars": len(rendered),
            "words": len(rendered.split()),
            "tokens_est": estimate_tokens(rendered),
            "token_method": TOKEN_METHOD,
            "markdown": rendered,
            "chunks": picked,
        }


_CACHED_INDEX: BM25Index | None = None


def get_index() -> BM25Index:
    global _CACHED_INDEX
    if _CACHED_INDEX is None:
        _CACHED_INDEX = BM25Index(build_corpus())
    return _CACHED_INDEX


def rag_query(
    query_text: str,
    top_k: int = 8,
    budget_tokens: int = 1200,
    stack: str = "",
    types: list[str] | None = None,
) -> dict[str, Any]:
    return get_index().query(
        query_text=query_text,
        top_k=top_k,
        budget_tokens=budget_tokens,
        stack=stack,
        types=types,
    )
