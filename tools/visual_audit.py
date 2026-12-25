#!/usr/bin/env python3
"""
visual_audit.py — Live browser runtime & 1:1 crop visual audit tool for ui-craft v4.0.1.

Checks what static regex cannot:
  - Desktop (1440x900) and Mobile (390x844) horizontal overflow & visual captures
  - Reduced-motion parity (390x844 overflow check)
  - Console errors, uncaught page errors, WebGL shader warnings/errors
  - Broken <img> elements (naturalWidth === 0)
  - Keyboard Tab focus ring visibility check
  - Mean requestAnimationFrame frame time (ms)
  - Fast 1:1 zoomed PIL crops (header, hero focal region, mobile fold)

Accepts either an http(s):// URL or a local .html file path (served briefly over
an ephemeral localhost port so fonts/modules load cleanly).

Usage:
  python ui_catalog.py audit-live path/to/index.html --out-dir audit_shots
"""

from __future__ import annotations

import argparse
import functools
import http.server
import io
import json
import socketserver
import sys
import threading
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError as exc:
    sys.stderr.write("ERROR: Pillow is required (`pip install pillow`).\n")
    raise SystemExit(1) from exc

try:
    from playwright.sync_api import sync_playwright
except ImportError as exc:
    sys.stderr.write("ERROR: Playwright is required (`pip install playwright`).\n")
    raise SystemExit(1) from exc


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

    def log_message(self, format: str, *args: Any) -> None:
        pass


def _start_static_server(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(_QuietHandler, directory=str(directory))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _save_jpeg(png_bytes: bytes, path: Path, max_w: int = 1440, quality: int = 88) -> Image.Image:
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    save_im = im
    if im.width > max_w:
        new_h = int(round(im.height * max_w / im.width))
        save_im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
    save_im.save(path, format="JPEG", quality=quality, optimize=True)
    return im


def run_audit(target: str, out_dir: Path, scroll_y: int = 0, wait_ms: int = 900) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    httpd = None
    url = target

    if not target.startswith(("http://", "https://")):
        p = Path(target).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Target not found: {p}")
        if p.is_file():
            httpd, port = _start_static_server(p.parent)
            url = f"http://127.0.0.1:{port}/{p.name}"
        else:
            httpd, port = _start_static_server(p)
            url = f"http://127.0.0.1:{port}/index.html"

    console_errors: list[str] = []
    page_errors: list[str] = []
    webgl_errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = None
            last_err = None
            for kwargs in ({"channel": "chrome", "headless": True}, {"headless": True}):
                try:
                    browser = p.chromium.launch(
                        args=[
                            "--use-gl=angle",
                            "--use-angle=swiftshader-webgl",
                            "--enable-unsafe-swiftshader",
                            "--ignore-gpu-blocklist",
                        ],
                        **kwargs,
                    )
                    break
                except Exception as exc:
                    last_err = exc
            if browser is None:
                raise RuntimeError(f"Could not launch Chromium: {last_err}")

            def wire_listeners(page: Any) -> None:
                def on_console(msg: Any) -> None:
                    txt = msg.text or ""
                    low = txt.lower()
                    if msg.type == "error":
                        console_errors.append(txt[:220])
                    if any(k in low for k in ("webgl", "shader", "glsl", "three.webglprogram")):
                        if msg.type in ("error", "warning"):
                            webgl_errors.append(txt[:220])

                page.on("console", on_console)
                page.on("pageerror", lambda err: page_errors.append(str(err)[:220]))

            # Desktop 1440x900
            ctx_d = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page_d = ctx_d.new_page()
            wire_listeners(page_d)
            page_d.goto(url, wait_until="domcontentloaded", timeout=25000)
            page_d.wait_for_timeout(wait_ms)
            if scroll_y > 0:
                page_d.evaluate(f"window.scrollTo(0, {scroll_y})")
                page_d.wait_for_timeout(400)

            desktop_metrics = page_d.evaluate(
                """() => new Promise(resolve => {
                    const overflow = Math.max(0, document.documentElement.scrollWidth - window.innerWidth);
                    const brokenImgs = Array.from(document.querySelectorAll('img'))
                        .filter(im => !im.complete || im.naturalWidth === 0).map(im => im.getAttribute('src') || 'unnamed');
                    const h1 = document.querySelector('h1');
                    const title = document.title || '';
                    const times = [];
                    let prev = performance.now();
                    function step(now) {
                        times.push(now - prev);
                        prev = now;
                        if (times.length < 16) requestAnimationFrame(step);
                        else {
                            const avg = times.slice(1).reduce((a,b) => a+b, 0) / Math.max(1, times.length - 1);
                            resolve({
                                overflow,
                                scrollHeight: document.documentElement.scrollHeight,
                                brokenImgs,
                                hasH1: !!h1,
                                title,
                                avgFrameMs: Number(avg.toFixed(2))
                            });
                        }
                    }
                    requestAnimationFrame(step);
                })"""
            )

            d_png = page_d.screenshot(type="png", full_page=False, timeout=20000)
            d_full_png = page_d.screenshot(type="png", full_page=True, timeout=20000)
            d_im = _save_jpeg(d_png, out_dir / "desktop_1440.jpg", max_w=1280)
            _save_jpeg(d_full_png, out_dir / "desktop_full.jpg", max_w=1280)

            # Fast 1:1 zoomed PIL crops
            d_im.crop((0, 0, min(1440, d_im.width), min(180, d_im.height))).save(out_dir / "crop_header.jpg", format="JPEG", quality=90)
            cx = max(0, (d_im.width - 760) // 2)
            d_im.crop((cx, 80, min(d_im.width, cx + 760), min(d_im.height, 680))).save(out_dir / "crop_hero.jpg", format="JPEG", quality=90)

            # Quick keyboard Tab focus check AFTER clean captures so no stray focus ring appears in screenshots
            focus_detected = False
            try:
                page_d.keyboard.press("Tab")
                page_d.wait_for_timeout(120)
                focus_detected = bool(
                    page_d.evaluate(
                        """() => {
                            const el = document.activeElement;
                            if (!el || el === document.body) return false;
                            const cs = getComputedStyle(el);
                            return (cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0)
                                || (cs.boxShadow && cs.boxShadow !== 'none');
                        }"""
                    )
                )
            except Exception:
                focus_detected = False
            ctx_d.close()

            # Mobile 390x844
            ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, reduced_motion="no-preference")
            page_m = ctx_m.new_page()
            wire_listeners(page_m)
            page_m.goto(url, wait_until="domcontentloaded", timeout=25000)
            page_m.wait_for_timeout(wait_ms)
            mobile_overflow = page_m.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
            m_png = page_m.screenshot(type="png", full_page=False, timeout=20000)
            m_im = _save_jpeg(m_png, out_dir / "mobile_390.jpg", max_w=390)
            m_im.crop((0, 0, m_im.width, min(520, m_im.height))).save(out_dir / "crop_mobile_fold.jpg", format="JPEG", quality=90)
            ctx_m.close()

            # Reduced motion check (Windows MinAnimate=0 parity)
            ctx_rm = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, reduced_motion="reduce")
            page_rm = ctx_rm.new_page()
            page_rm.goto(url, wait_until="domcontentloaded", timeout=25000)
            page_rm.wait_for_timeout(450)
            rm_overflow = page_rm.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
            ctx_rm.close()

            browser.close()
    finally:
        if httpd is not None:
            httpd.shutdown()
            httpd.server_close()

    return {
        "target": target,
        "title": desktop_metrics["title"],
        "console_errors": console_errors,
        "page_errors": page_errors,
        "webgl_errors": webgl_errors,
        "desktop_overflow_px": desktop_metrics["overflow"],
        "mobile_overflow_px": mobile_overflow,
        "reduced_motion_overflow_px": rm_overflow,
        "broken_images": desktop_metrics["brokenImgs"],
        "focus_visible_detected": focus_detected,
        "avg_frame_ms": desktop_metrics["avgFrameMs"],
        "desktop_scroll_height_px": desktop_metrics["scrollHeight"],
        "shots_dir": str(out_dir).replace("\\", "/"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Live Playwright + PIL 1:1 crop audit for ui-craft v4.0.1")
    ap.add_argument("target", help="URL or local .html file path")
    ap.add_argument("--out-dir", default="audit_shots")
    ap.add_argument("--scroll", type=int, default=0)
    ap.add_argument("--wait-ms", type=int, default=900)
    args = ap.parse_args()
    report = run_audit(args.target, Path(args.out_dir), scroll_y=args.scroll, wait_ms=args.wait_ms)
    print(json.dumps(report, indent=2))
    failed = bool(report["console_errors"] or report["page_errors"] or report["webgl_errors"] or report["broken_images"])
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
