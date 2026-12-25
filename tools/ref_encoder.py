#!/usr/bin/env python3
"""
ref_encoder.py — Zero-Image Visual Blueprint Encoder for ui-craft v4.0.0.

Analyzes local images (or a per-style inbox directory such as `ui-craft-ref-inbox/`)
and writes compact, objective visual metrics (palette, luminance, contrast, density,
axis bias, edge-seam check) into `references/style_blueprints.json`.

STRICT ZERO-IMAGE CONTRACT:
- Does NOT save thumbnail copies into the repo by default (no image binaries, no ASCII bloat).
- Does NOT store absolute local user filesystem paths in committed JSON.
- Preserves human/agent-curated `feel`, `must_have_features`, `look_landmarks`,
  `typography_rules`, `surface_and_lighting`, and `anti_patterns` during `--inbox` merge.

Usage:
  python ref_encoder.py --inbox "../ui-craft-ref-inbox" --out "../references/style_blueprints.json"
  python ref_encoder.py --input path/to/img.png --id palette-probe --stdout-only
"""

from __future__ import annotations

import argparse
import colorsys
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageFilter, ImageOps
except ImportError as exc:
    sys.stderr.write("ERROR: Pillow is required (`pip install pillow`).\n")
    raise SystemExit(1) from exc

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def srgb_to_linear(c: float) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return 0.2126 * srgb_to_linear(r) + 0.7152 * srgb_to_linear(g) + 0.0722 * srgb_to_linear(b)


def contrast_ratio(l1: float, l2: float) -> float:
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def classify_temp(rgb: tuple[int, int, int]) -> str:
    r, g, b = rgb
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    if s < 0.09:
        if v < 0.16:
            return "obsidian-neutral"
        if v > 0.85:
            return "bone-neutral"
        return "neutral"
    deg = h * 360.0
    if deg < 55 or deg >= 325:
        return "warm"
    if 55 <= deg < 150:
        return "olive-green"
    if 150 <= deg < 260:
        return "cool"
    return "violet-magenta"


def classify_role(hex_lum: float, sat: float, pct: float) -> str:
    if pct >= 35:
        return "canvas-bg" if hex_lum < 0.25 or hex_lum > 0.75 else "dominant-field"
    if sat >= 0.28 and 0.08 <= hex_lum <= 0.78:
        return "accent"
    if hex_lum < 0.20:
        return "deep-surface"
    if hex_lum > 0.72:
        return "light-ink-or-plate"
    return "muted-midtone"


def _pixels(im: Image.Image) -> list[int]:
    if hasattr(im, "get_flattened_data"):
        return list(im.get_flattened_data())
    return list(im.getdata())


def extract_palette(img: Image.Image, max_colors: int = 6) -> list[dict[str, Any]]:
    small = img.copy().convert("RGB")
    small.thumbnail((240, 240), Image.Resampling.LANCZOS)
    quant = small.quantize(colors=10, method=Image.Quantize.MEDIANCUT)
    raw_palette = quant.getpalette() or []
    counts = sorted(quant.getcolors(maxcolors=256 * 256) or [], reverse=True)
    total = sum(c for c, _ in counts) or 1

    merged: list[dict[str, Any]] = []
    for count, idx in counts:
        r, g, b = raw_palette[idx * 3], raw_palette[idx * 3 + 1], raw_palette[idx * 3 + 2]
        hit = None
        for m in merged:
            dr, dg, db = r - m["_rgb"][0], g - m["_rgb"][1], b - m["_rgb"][2]
            if math.sqrt(dr * dr + dg * dg + db * db) < 26:
                hit = m
                break
        if hit:
            new_c = hit["_count"] + count
            hit["_rgb"] = (
                (hit["_rgb"][0] * hit["_count"] + r * count) / new_c,
                (hit["_rgb"][1] * hit["_count"] + g * count) / new_c,
                (hit["_rgb"][2] * hit["_count"] + b * count) / new_c,
            )
            hit["_count"] = new_c
        else:
            merged.append({"_rgb": (float(r), float(g), float(b)), "_count": count})

    merged.sort(key=lambda x: x["_count"], reverse=True)
    results = []
    for item in merged[:max_colors]:
        rgb = (int(round(item["_rgb"][0])), int(round(item["_rgb"][1])), int(round(item["_rgb"][2])))
        lum = relative_luminance(rgb)
        _, sat, _ = colorsys.rgb_to_hsv(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
        pct = round(100.0 * item["_count"] / total, 1)
        results.append(
            {
                "hex": rgb_to_hex(rgb),
                "pct": pct,
                "luminance": round(lum, 3),
                "temp": classify_temp(rgb),
                "saturation": round(sat, 2),
                "role_hint": classify_role(lum, sat, pct),
                "contrast_vs_white": contrast_ratio(lum, 1.0),
                "contrast_vs_near_black": contrast_ratio(lum, relative_luminance((12, 12, 11))),
            }
        )
    return results


def compute_metrics(img: Image.Image) -> dict[str, Any]:
    rgb_img = img.convert("RGB")
    w, h = rgb_img.size
    ratio = round(w / h, 3) if h else 1.0
    sample = rgb_img.copy()
    sample.thumbnail((320, 320), Image.Resampling.LANCZOS)
    gray = ImageOps.grayscale(sample)
    sw, sh = gray.size
    gpx = _pixels(gray)
    total = len(gpx) or 1

    mean_lum = sum(gpx) / total / 255.0
    dark_share = sum(1 for v in gpx if v < 52) / total
    light_share = sum(1 for v in gpx if v > 205) / total

    gx_sum = gy_sum = 0.0
    strong_edges = low_grad_pixels = 0
    for y in range(1, sh - 1):
        row_off = y * sw
        for x in range(1, sw - 1):
            dx = abs(gpx[row_off + x + 1] - gpx[row_off + x - 1])
            dy = abs(gpx[row_off + sw + x] - gpx[row_off - sw + x])
            gx_sum += dx
            gy_sum += dy
            mag = dx + dy
            if mag > 42:
                strong_edges += 1
            if mag < 10:
                low_grad_pixels += 1

    inner_total = max(1, (sw - 2) * (sh - 2))
    edge_density = strong_edges / inner_total
    negative_space_ratio = low_grad_pixels / inner_total
    axis_ratio = gx_sum / max(1.0, gy_sum)
    axis_bias = "vertical-lines-dominant" if axis_ratio > 1.22 else ("horizontal-bands-dominant" if axis_ratio < 0.82 else "balanced-grid")

    # Left/right edge seam delta (useful when probing textures!)
    lr_diff = sum(abs(gpx[y * sw] - gpx[y * sw + (sw - 1)]) for y in range(sh)) / max(1, sh)

    if negative_space_ratio >= 0.72 and edge_density < 0.14:
        density = "spacious-restrained"
    elif negative_space_ratio >= 0.52 and edge_density < 0.24:
        density = "balanced-editorial"
    else:
        density = "dense-complex"

    tone = "dark-canvas" if dark_share >= 0.45 else ("light-canvas" if light_share >= 0.45 else "mixed-contrast")
    edge_px = _pixels(gray.filter(ImageFilter.FIND_EDGES))
    edge_energy = round(sum(edge_px) / max(1, len(edge_px)) / 255.0, 3)

    return {
        "aspect_ratio": ratio,
        "tone_class": tone,
        "density_class": density,
        "mean_luminance": round(mean_lum, 3),
        "dark_share": round(dark_share, 3),
        "light_share": round(light_share, 3),
        "negative_space_ratio": round(negative_space_ratio, 3),
        "edge_density": round(edge_density, 3),
        "edge_energy": edge_energy,
        "axis_bias": axis_bias,
        "lr_edge_delta_255": round(lr_diff, 1),
    }


def analyze_single(img_path: Path, ref_id: str) -> dict[str, Any]:
    with Image.open(img_path) as im:
        palette = extract_palette(im, max_colors=6)
        metrics = compute_metrics(im)
    bg_lum = palette[0]["luminance"]
    ink_hex = "#eee8dc" if bg_lum < 0.35 else "#141412"
    muted_hex = "#9a9387" if bg_lum < 0.35 else "#5b5851"
    accent_candidates = [p for p in palette[1:] if p["saturation"] >= 0.22 and 0.08 <= p["luminance"] <= 0.78]
    accent_hex = accent_candidates[0]["hex"] if accent_candidates else (palette[1]["hex"] if len(palette) > 1 else ink_hex)
    return {
        "id": ref_id,
        "metrics": metrics,
        "palette": palette,
        "derived_tokens_hint": {"bg": palette[0]["hex"], "ink": ink_hex, "muted": muted_hex, "accent": accent_hex},
    }


def encode_inbox(inbox_dir: Path, out_path: Path) -> int:
    if not inbox_dir.exists():
        sys.stderr.write(f"Inbox folder not found: {inbox_dir}\n")
        return 1
    data = json.loads(out_path.read_text(encoding="utf-8")) if out_path.exists() else {"version": "4.0.0", "blueprints": []}
    bp_map = {b["id"]: b for b in data.get("blueprints", []) if isinstance(b, dict) and "id" in b}
    encoded_styles = 0
    encoded_imgs = 0

    for sub in sorted(p for p in inbox_dir.iterdir() if p.is_dir() and not p.name.startswith("_")):
        imgs = sorted(f for f in sub.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS)
        if not imgs:
            continue
        style_id = sub.name.lower()
        samples = [analyze_single(img_p, f"{style_id}-{i+1}") for i, img_p in enumerate(imgs)]
        avg_neg = round(sum(s["metrics"]["negative_space_ratio"] for s in samples) / len(samples), 3)
        avg_edge = round(sum(s["metrics"]["edge_density"] for s in samples) / len(samples), 3)
        avg_lum = round(sum(s["metrics"]["mean_luminance"] for s in samples) / len(samples), 3)
        tones = [s["metrics"]["tone_class"] for s in samples]
        dominant_tone = max(set(tones), key=tones.count)
        bp = bp_map.setdefault(
            style_id,
            {
                "id": style_id,
                "name": style_id.replace("-", " ").title(),
                "feel": [],
                "must_have_features": [],
                "look_landmarks": [],
                "palette_architecture": "",
                "typography_rules": "",
                "surface_and_lighting": "",
                "anti_patterns": [],
            },
        )
        bp["encoding_source"] = "user_inbox_encoded_zero_image"
        bp["encoded_ref_count"] = len(samples)
        bp["encoded_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        bp["measured_profile"] = {
            "dominant_tone": dominant_tone,
            "avg_mean_luminance": avg_lum,
            "avg_negative_space_ratio": avg_neg,
            "avg_edge_density": avg_edge,
            "sample_palettes": [[p["hex"] for p in s["palette"][:4]] for s in samples],
            "sample_derived_tokens": [s["derived_tokens_hint"] for s in samples],
        }
        encoded_styles += 1
        encoded_imgs += len(samples)
        print(f"[ok] {style_id}: {len(samples)} image(s) -> tone={dominant_tone} neg={avg_neg} edge={avg_edge}")

    data["version"] = "4.0.0"
    data["blueprints"] = list(bp_map.values())
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"[saved] Zero-image blueprints updated: {encoded_styles} style(s) from {encoded_imgs} image(s) -> {out_path}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-image visual blueprint encoder for ui-craft v4.0.0")
    ap.add_argument("--inbox", help="Directory of <style_id>/ folders containing images to encode into style_blueprints.json")
    ap.add_argument("--input", help="Single local image path (e.g. for --stdout-only palette probe)")
    ap.add_argument("--id", default="probe")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "references" / "style_blueprints.json"))
    ap.add_argument("--stdout-only", action="store_true")
    args = ap.parse_args()

    if args.inbox:
        return encode_inbox(Path(args.inbox), Path(args.out))
    if args.input:
        rec = analyze_single(Path(args.input).resolve(), args.id)
        if args.stdout_only:
            print(json.dumps(rec, indent=2))
            return 0
        sys.stderr.write("Use --stdout-only for single probes or --inbox <dir> to merge zero-image blueprints.\n")
        return 1
    ap.error("Provide --inbox <dir> or --input <file> --stdout-only")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
