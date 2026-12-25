#!/usr/bin/env python3
"""
asset_fetcher.py — Polite, license-safe real asset & reference downloader for ui-craft.

Fetches REAL high-resolution imagery from sanctioned open/public-domain APIs
(currently NASA Image & Video Library: images-api.nasa.gov) or explicit public
image URLs that permit fetching via robots.txt. Refuses auth-walled, CAPTCHA-gated,
or robots-disallowed sites (such as Pinterest scraping) without bypassing controls.

Outputs:
  - Downloaded local images in --out-dir (optimized JPEG/PNG, deduplicated)
  - Attribution/license ledger in <out-dir>/manifest.json
  - Optional automatic visual encoding via ref_encoder.py into encodings.json

Examples:
  python asset_fetcher.py nasa "space station cupola earth orbit" --limit 4 --out-dir benchmark/assets-r4 --encode
  python asset_fetcher.py url "https://example.com/open-photo.jpg" --id custom-ref --out-dir benchmark/assets-r4 --encode
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError as exc:
    sys.stderr.write("ERROR: Pillow is required (`pip install pillow`).\n")
    raise SystemExit(1) from exc

USER_AGENT = "ui-craft-asset-fetcher/1.0 (open-archive study & benchmark asset loader)"
MAX_BYTES = 18 * 1024 * 1024
REF_ENCODER = Path(__file__).resolve().parent / "ref_encoder.py"
BLOCKED_DOMAINS = (
    "pinterest.",
    "pin.it",
    "instagram.com",
    "facebook.com",
    "x.com",
    "twitter.com",
    "behance.net",
    "dribbble.com",
)


def slugify(text: str, max_len: int = 42) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (s[:max_len].rstrip("-")) or "asset"


def is_blocked_domain(url: str) -> str | None:
    host = urllib.parse.urlparse(url).netloc.lower()
    for pat in BLOCKED_DOMAINS:
        if pat in host:
            return f"Host '{host}' commonly restricts automated scraping / requires login (e.g. Pinterest/social). Use NASA public-domain API or manually saved local files with ref_encoder.py --input."
    return None


def robots_allows(url: str) -> tuple[bool, str]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"Unsupported scheme: {parsed.scheme}"
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = urllib.robotparser.RobotFileParser()
    req = urllib.request.Request(robots_url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            raw = resp.read(256 * 1024).decode("utf-8", errors="ignore")
        rp.parse(raw.splitlines())
        ok = rp.can_fetch(USER_AGENT, url)
        return ok, "allowed" if ok else "disallowed by robots.txt"
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return True, "no robots.txt"
        return False, f"robots.txt HTTP {e.code}"
    except Exception as e:
        return False, f"robots.txt error: {e}"


def safe_url(url: str) -> str:
    parts = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(urllib.parse.unquote(parts.path), safe="/:%~-_.+!$&'()*+,;=@")
    query = urllib.parse.quote(urllib.parse.unquote(parts.query), safe="=&%+-_.:")
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, query, parts.fragment))


def fetch_bytes(url: str, accept: str = "*/*", check_robots: bool = True) -> tuple[bytes, str]:
    url = safe_url(url)
    blocked = is_blocked_domain(url)
    if blocked:
        raise RuntimeError(blocked)
    if check_robots:
        ok, reason = robots_allows(url)
        if not ok:
            raise RuntimeError(f"Refused fetch ({reason}): {url}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    with urllib.request.urlopen(req, timeout=18) as resp:
        ctype = resp.headers.get("Content-Type", "").lower()
        data = resp.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise RuntimeError(f"Response exceeds {MAX_BYTES} bytes")
        return data, ctype


def optimize_and_save(raw: bytes, out_path: Path, max_dim: int = 1600, quality: int = 84) -> tuple[int, int, str]:
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, format="JPEG", quality=quality, optimize=True)
    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()[:12]
    return im.size[0], im.size[1], digest


def load_manifest(out_dir: Path) -> dict[str, Any]:
    mf = out_dir / "manifest.json"
    if mf.exists():
        return json.loads(mf.read_text(encoding="utf-8-sig"))
    return {
        "version": "1.0.0",
        "license_note": "See each asset entry's license field (NASA Public Domain or CMA CC0 1.0 Open Access). Verify individual credits before commercial redistribution.",
        "assets": [],
    }


def save_manifest(out_dir: Path, data: dict[str, Any]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "manifest.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


def encode_downloaded(records: list[dict[str, Any]], style_ids: str, tags: str, out_json: Path | None) -> None:
    if not records:
        return
    batch = [
        {
            "id": r["id"],
            "label": r["title"],
            "input": r["local_path"],
            "tags": tags or "scifi,space,photo,asset",
            "style_ids": style_ids or "retro-futurism,dark-mode-ui",
            "composition_notes": f"Real public-domain asset ({r['source_api']}). {r.get('description', '')[:180]}",
            "do_not_copy": "Preserve attribution credit; derive palette and tonal rhythm from image.",
            "rights_note": r["license"],
        }
        for r in records
    ]
    tmp_manifest = Path(records[0]["local_path"]).parent / "_encode_batch_tmp.json"
    tmp_manifest.write_text(json.dumps(batch, indent=2), encoding="utf-8")
    cmd = [sys.executable, str(REF_ENCODER), "--batch", str(tmp_manifest)]
    if out_json:
        cmd.extend(["--out", str(out_json)])
    try:
        subprocess.run(cmd, check=False)
    finally:
        if tmp_manifest.exists():
            tmp_manifest.unlink()


def cmd_nasa(args: argparse.Namespace) -> int:
    q = urllib.parse.urlencode({"q": args.query, "media_type": "image", "page_size": str(min(25, max(args.limit * 3, 12)))})
    api_url = f"https://images-api.nasa.gov/search?{q}"
    print(f"[nasa] Querying public NASA Image API: {args.query!r}")
    raw_json, ctype = fetch_bytes(api_url, accept="application/json", check_robots=False)
    if "json" not in ctype and not raw_json.lstrip().startswith(b"{"):
        sys.stderr.write(f"Unexpected NASA API content-type: {ctype}\n")
        return 2
    payload = json.loads(raw_json.decode("utf-8"))
    items = payload.get("collection", {}).get("items", [])
    if not items:
        sys.stderr.write(f"No NASA assets found for query: {args.query}\n")
        return 1

    out_dir = Path(args.out_dir).resolve()
    manifest = load_manifest(out_dir)
    existing_ids = {a["id"] for a in manifest["assets"]}
    existing_nasa = {a.get("nasa_id") for a in manifest["assets"]}

    saved_now: list[dict[str, Any]] = []
    for item in items:
        if len(saved_now) >= args.limit:
            break
        data_list = item.get("data", [])
        links = item.get("links", [])
        if not data_list or not links:
            continue
        meta = data_list[0]
        nasa_id = meta.get("nasa_id", "")
        if not nasa_id or nasa_id in existing_nasa:
            continue
        title = str(meta.get("title", nasa_id)).strip()
        if any(bad in title.lower() for bad in ("insignia", "patch", "logo", "emblem", "infographic", "chart", "diagram", "illustration")):
            continue
        href = None
        for lk in links:
            if lk.get("render") == "image" and lk.get("href"):
                href = lk["href"]
                break
        if not href:
            continue

        # Attempt to pick a larger medium/large JPEG variant from the asset collection JSON if available
        chosen_url = href.replace("http://", "https://")
        asset_manifest_url = item.get("href", "")
        if asset_manifest_url.startswith("http"):
            try:
                am_raw, _ = fetch_bytes(asset_manifest_url.replace("http://", "https://"), accept="application/json", check_robots=False)
                urls = json.loads(am_raw.decode("utf-8"))
                for pref in ("~large.jpg", "~medium.jpg", "~orig.jpg"):
                    hit = next((u for u in urls if isinstance(u, str) and u.endswith(pref)), None)
                    if hit:
                        chosen_url = hit.replace("http://", "https://")
                        break
            except Exception:
                pass

        try:
            img_raw, img_ct = fetch_bytes(chosen_url, accept="image/*", check_robots=False)
            if not img_ct.startswith("image/"):
                continue
            probe = Image.open(io.BytesIO(img_raw))
            pw, ph = probe.size
            if pw < args.min_width or ph < args.min_height:
                continue
            aspect = pw / max(1, ph)
            if args.orientation == "landscape" and aspect < 1.15:
                continue
            if args.orientation == "portrait" and aspect > 0.9:
                continue

            base_slug = f"{args.prefix}-{slugify(title, 26)}" if args.prefix else f"nasa-{slugify(title, 28)}"
            asset_id = base_slug
            counter = 2
            while asset_id in existing_ids:
                asset_id = f"{base_slug}-{counter}"
                counter += 1

            out_path = out_dir / f"{asset_id}.jpg"
            w, h, sha = optimize_and_save(img_raw, out_path, max_dim=args.max_dim, quality=85)
            rec = {
                "id": asset_id,
                "nasa_id": nasa_id,
                "title": title,
                "description": str(meta.get("description", ""))[:280],
                "center": meta.get("center", "NASA"),
                "date_created": meta.get("date_created", ""),
                "source_api": "images-api.nasa.gov",
                "source_url": chosen_url,
                "local_path": str(out_path.as_posix()),
                "filename": out_path.name,
                "dimensions": f"{w}x{h}",
                "aspect_ratio": round(w / max(1, h), 3),
                "sha256_12": sha,
                "license": "NASA Public Domain (credit NASA / center; check third-party notices)",
                "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            manifest["assets"].append(rec)
            existing_ids.add(asset_id)
            existing_nasa.add(nasa_id)
            saved_now.append(rec)
            print(f"[ok] {asset_id} ({w}x{h}) <- {title[:60]}")
            time.sleep(0.35)  # polite pacing
        except Exception as exc:
            print(f"[skip] {nasa_id}: {exc}", file=sys.stderr)

    save_manifest(out_dir, manifest)
    if args.encode and saved_now:
        out_json = Path(args.encodings_out) if args.encodings_out else None
        encode_downloaded(saved_now, args.styles, args.tags, out_json)

    print(f"[done] Saved {len(saved_now)} asset(s) to {out_dir}")
    return 0 if saved_now else 2


def cmd_url(args: argparse.Namespace) -> int:
    url = args.url
    out_dir = Path(args.out_dir).resolve()
    try:
        raw, ctype = fetch_bytes(url, accept="image/*", check_robots=True)
    except Exception as exc:
        sys.stderr.write(f"[refused] {exc}\n")
        return 2
    if not ctype.startswith("image/"):
        sys.stderr.write(f"[refused] Non-image Content-Type '{ctype}' (possible gate/HTML page)\n")
        return 2

    asset_id = slugify(args.id, 48)
    out_path = out_dir / f"{asset_id}.jpg"
    w, h, sha = optimize_and_save(raw, out_path, max_dim=args.max_dim, quality=85)
    manifest = load_manifest(out_dir)
    rec = {
        "id": asset_id,
        "title": args.title or asset_id,
        "source_api": "direct-public-url",
        "source_url": url,
        "local_path": str(out_path.as_posix()),
        "filename": out_path.name,
        "dimensions": f"{w}x{h}",
        "aspect_ratio": round(w / max(1, h), 3),
        "sha256_12": sha,
        "license": args.license,
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    manifest["assets"].append(rec)
    save_manifest(out_dir, manifest)
    if args.encode:
        out_json = Path(args.encodings_out) if args.encodings_out else None
        encode_downloaded([rec], args.styles, args.tags, out_json)
    print(f"[ok] {asset_id} ({w}x{h}) -> {out_path}")
    return 0


def cmd_cma(args: argparse.Namespace) -> int:
    q = urllib.parse.urlencode({"q": args.query, "has_image": "1", "cc0": "1", "limit": str(min(25, max(args.limit * 4, 12)))})
    search_url = f"https://openaccess-api.clevelandart.org/api/artworks/?{q}"
    print(f"[cma] Querying Cleveland Museum of Art CC0 API: {args.query!r}")
    raw_search, _ = fetch_bytes(search_url, accept="application/json", check_robots=False)
    items = json.loads(raw_search.decode("utf-8")).get("data") or []
    if not items:
        sys.stderr.write(f"No CMA CC0 artworks found for: {args.query}\n")
        return 1

    out_dir = Path(args.out_dir).resolve()
    manifest = load_manifest(out_dir)
    existing_ids = {a["id"] for a in manifest["assets"]}
    existing_cma = {a.get("cma_id") for a in manifest["assets"]}

    saved_now: list[dict[str, Any]] = []
    for meta in items:
        if len(saved_now) >= args.limit:
            break
        oid = meta.get("id")
        if not oid or oid in existing_cma:
            continue
        if meta.get("share_license_status") != "CC0":
            continue
        imgs = meta.get("images") or {}
        img_info = imgs.get("web") or imgs.get("print") or {}
        img_url = img_info.get("url")
        if not img_url:
            continue
        title = str(meta.get("title") or f"cma-{oid}").strip()
        if any(b in title.lower() for b in ("fragment", "diagram", "map", "chart", "inscription", "box", "lid only")):
            continue

        try:
            img_raw, img_ct = fetch_bytes(img_url, accept="image/*", check_robots=False)
            if not img_ct.startswith("image/"):
                continue
            probe = Image.open(io.BytesIO(img_raw))
            pw, ph = probe.size
            if pw < args.min_width or ph < args.min_height:
                continue
            aspect = pw / max(1, ph)
            if args.orientation == "landscape" and aspect < 1.05:
                continue
            if args.orientation == "portrait" and aspect > 0.95:
                continue

            base_slug = f"{args.prefix}-{slugify(title, 26)}" if args.prefix else f"cma-{slugify(title, 28)}"
            asset_id = base_slug
            counter = 2
            while asset_id in existing_ids:
                asset_id = f"{base_slug}-{counter}"
                counter += 1

            out_path = out_dir / f"{asset_id}.jpg"
            w, h, sha = optimize_and_save(img_raw, out_path, max_dim=args.max_dim, quality=86)
            creators = ", ".join(c.get("description", "") for c in (meta.get("creators") or []) if c.get("description"))
            period = meta.get("creation_date") or ""
            culture = ", ".join(meta.get("culture") or [])
            technique = meta.get("technique") or ""
            rec = {
                "id": asset_id,
                "cma_id": oid,
                "title": title,
                "description": "; ".join(p for p in (creators or culture, period, technique) if p),
                "center": "Cleveland Museum of Art (Open Access CC0)",
                "date_created": period,
                "source_api": "openaccess-api.clevelandart.org",
                "source_url": meta.get("url") or img_url,
                "local_path": str(out_path.as_posix()),
                "filename": out_path.name,
                "dimensions": f"{w}x{h}",
                "aspect_ratio": round(w / max(1, h), 3),
                "sha256_12": sha,
                "license": "CC0 1.0 Public Domain (Cleveland Museum of Art Open Access)",
                "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            manifest["assets"].append(rec)
            existing_ids.add(asset_id)
            existing_cma.add(oid)
            saved_now.append(rec)
            print(f"[ok] {asset_id} ({w}x{h}) <- {title[:56]} [{period}]")
            time.sleep(0.3)
        except Exception as exc:
            print(f"[skip] cma:{oid}: {exc}", file=sys.stderr)

    save_manifest(out_dir, manifest)
    if args.encode and saved_now:
        out_json = Path(args.encodings_out) if args.encodings_out else None
        encode_downloaded(saved_now, args.styles, args.tags, out_json)
    print(f"[done] Saved {len(saved_now)} CMA CC0 asset(s) to {out_dir}")
    return 0 if saved_now else 2


def main() -> int:
    parser = argparse.ArgumentParser(description="License-safe real asset & reference downloader for ui-craft.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cma = sub.add_parser("cma", help="Fetch real CC0 Public Domain artworks/objects from Cleveland Museum of Art Open Access API")
    p_cma.add_argument("query", help="Search keywords (e.g. 'Japanese tea bowl')")
    p_cma.add_argument("--limit", type=int, default=2)
    p_cma.add_argument("--prefix", default="")
    p_cma.add_argument("--orientation", choices=["any", "landscape", "portrait"], default="any")
    p_cma.add_argument("--min-width", type=int, default=550)
    p_cma.add_argument("--min-height", type=int, default=450)
    p_cma.add_argument("--max-dim", type=int, default=1400)
    p_cma.add_argument("--out-dir", required=True)
    p_cma.add_argument("--encode", action="store_true")
    p_cma.add_argument("--styles", default="wabi-sabi,editorial-design")
    p_cma.add_argument("--tags", default="wabi-sabi,ceramics,craft,cc0,photo")
    p_cma.add_argument("--encodings-out", default="")
    p_cma.set_defaults(func=cmd_cma)

    p_nasa = sub.add_parser("nasa", help="Fetch real public-domain imagery from NASA Images API")
    p_nasa.add_argument("query", help="Search keywords (e.g. 'international space station earth night')")
    p_nasa.add_argument("--limit", type=int, default=3)
    p_nasa.add_argument("--prefix", default="")
    p_nasa.add_argument("--orientation", choices=["any", "landscape", "portrait"], default="any")
    p_nasa.add_argument("--min-width", type=int, default=700)
    p_nasa.add_argument("--min-height", type=int, default=450)
    p_nasa.add_argument("--max-dim", type=int, default=1600)
    p_nasa.add_argument("--out-dir", required=True)
    p_nasa.add_argument("--encode", action="store_true")
    p_nasa.add_argument("--styles", default="retro-futurism,editorial-design")
    p_nasa.add_argument("--tags", default="scifi,space,nasa,photo")
    p_nasa.add_argument("--encodings-out", default="")
    p_nasa.set_defaults(func=cmd_nasa)

    p_url = sub.add_parser("url", help="Fetch a single public image URL (checks robots.txt & refuses gated hosts)")
    p_url.add_argument("url")
    p_url.add_argument("--id", required=True)
    p_url.add_argument("--title", default="")
    p_url.add_argument("--license", default="Verify item-level license before redistribution")
    p_url.add_argument("--max-dim", type=int, default=1600)
    p_url.add_argument("--out-dir", required=True)
    p_url.add_argument("--encode", action="store_true")
    p_url.add_argument("--styles", default="")
    p_url.add_argument("--tags", default="")
    p_url.add_argument("--encodings-out", default="")
    p_url.set_defaults(func=cmd_url)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
