"""Local preview server for the downloaded Yunizo Labs snapshot.

The site was saved as static HTML, but the original Next.js app still asks for
extensionless routes (/tools) and the image optimizer (/_next/image). This
server maps those onto the files in this folder.
"""

from __future__ import annotations

import argparse
import mimetypes
import re
import urllib.parse
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent

NEXT_SCRIPT_SRC = re.compile(
    r"<script[^>]+src=['\"][^'\"]*_next/static/[^'\"]*['\"][^>]*>\s*</script>",
    re.IGNORECASE,
)
NEXT_PRELOAD_SCRIPT = re.compile(
    r"<link[^>]+as=['\"]script['\"][^>]*>",
    re.IGNORECASE,
)
NEXT_FLIGHT = re.compile(
    r"<script\b[^>]*>(?:(?!</script>).)*__next_f(?:(?!</script>).)*</script>",
    re.IGNORECASE | re.DOTALL,
)


def strip_next_runtime(html: str) -> str:
    """Keep the downloaded markup; drop Next.js hydration so it cannot blank pages."""
    html = NEXT_SCRIPT_SRC.sub("", html)
    html = NEXT_PRELOAD_SCRIPT.sub("", html)
    html = NEXT_FLIGHT.sub("", html)
    return html


def guess_type(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    if mime:
        return mime
    suffix = path.suffix.lower()
    return {
        ".webp": "image/webp",
        ".woff2": "font/woff2",
        ".woff": "font/woff",
    }.get(suffix, "application/octet-stream")


def encode_next_image_name(url_path: str) -> str:
    # Downloader saved /_next/image?url=/logo.png as image.url_2Flogo.png_w_....png
    return "url_" + urllib.parse.quote(url_path, safe="").replace("%", "")


class SnapshotHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        sys_stdout = __import__("sys").stderr
        sys_stdout.write("%s - %s\n" % (self.address_string(), fmt % args))

    def do_GET(self) -> None:
        self._serve()

    def do_HEAD(self) -> None:
        self._serve(head_only=True)

    def _serve(self, head_only: bool = False) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(parsed.path)
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/_next/image":
            file_path = self._resolve_next_image(qs)
            if file_path:
                self._send_file(file_path, head_only)
                return
            self.send_error(404, "Image not found")
            return

        file_path = self._resolve_page(path)
        if file_path is None:
            self.send_error(404, "File not found")
            return

        if file_path.suffix.lower() in {".html", ".htm"}:
            html = file_path.read_text(encoding="utf-8", errors="ignore")
            html = strip_next_runtime(html)
            data = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if not head_only:
                self.wfile.write(data)
            return

        self._send_file(file_path, head_only)

    def _send_file(self, file_path: Path, head_only: bool) -> None:
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", guess_type(file_path))
        self.send_header("Content-Length", str(len(data)))
        if file_path.name.lower() in {"logo.png", "favicon.png", "favicon.ico"}:
            self.send_header("Cache-Control", "no-cache")
        else:
            self.send_header("Cache-Control", "public, max-age=3600")
        self.end_headers()
        if not head_only:
            self.wfile.write(data)

    def _resolve_page(self, url_path: str) -> Path | None:
        if url_path in {"", "/"}:
            index = ROOT / "index.html"
            return index if index.is_file() else None

        rel = url_path.lstrip("/")
        candidate = ROOT / rel

        if candidate.is_file():
            return candidate

        html_file = ROOT / f"{rel}.html"
        if html_file.is_file():
            return html_file

        # /tools and /tools/ should serve tools.html, not the tools/ folder listing
        trimmed = rel.rstrip("/")
        sibling_html = ROOT / f"{trimmed}.html"
        if sibling_html.is_file():
            return sibling_html

        # Nested pages link "All Tools" as tools/index.html
        if trimmed.endswith("/index"):
            parent_html = ROOT / f"{trimmed[: -len('/index')]}.html"
            if parent_html.is_file():
                return parent_html
        if trimmed.endswith("/index.html"):
            parent_html = ROOT / f"{trimmed[: -len('/index.html')]}.html"
            if parent_html.is_file():
                return parent_html

        if candidate.is_dir():
            nested_index = candidate / "index.html"
            if nested_index.is_file():
                return nested_index

        if url_path in {"/favicon.ico", "/apple-touch-icon.png"}:
            logo = ROOT / "logo.png"
            if logo.is_file():
                return logo

        if rel.startswith("uploads/"):
            fuzzy = self._fuzzy_upload(Path(rel).name)
            if fuzzy:
                return fuzzy

        return None

    def _resolve_next_image(self, qs: dict[str, list[str]]) -> Path | None:
        raw = (qs.get("url") or [""])[0]
        if not raw:
            return None
        url_path = urllib.parse.unquote(raw)
        if url_path.startswith("http://") or url_path.startswith("https://"):
            parsed = urllib.parse.urlparse(url_path)
            url_path = parsed.path
        if not url_path.startswith("/"):
            url_path = "/" + url_path

        direct = ROOT / url_path.lstrip("/")
        if direct.is_file():
            return direct

        if url_path.startswith("/uploads/"):
            fuzzy = self._fuzzy_upload(Path(url_path).name)
            if fuzzy:
                return fuzzy

        saved = self._saved_optimizer_file(url_path)
        if saved:
            return saved

        if url_path in {"/logo.png", "/favicon.ico"}:
            logo = ROOT / "logo.png"
            if logo.is_file():
                return logo
            fallback = ROOT / "_next" / "image.url_2Flogo.png_w_3840_q_75.png"
            if fallback.is_file():
                return fallback

        return None

    def _fuzzy_upload(self, name: str) -> Path | None:
        uploads = ROOT / "uploads"
        if not uploads.is_dir():
            return None
        exact = uploads / name
        if exact.is_file():
            return exact
        stem = Path(name).stem
        matches = [
            p
            for p in uploads.iterdir()
            if p.is_file() and (p.name == name or p.stem.startswith(stem) or stem in p.stem)
        ]
        if not matches:
            return None
        matches.sort(key=lambda p: (p.name != name, len(p.name)))
        return matches[0]

    def _saved_optimizer_file(self, url_path: str) -> Path | None:
        nxt = ROOT / "_next"
        if not nxt.is_dir():
            return None
        encoded = encode_next_image_name(url_path)
        matches = [
            p
            for p in nxt.iterdir()
            if p.is_file() and p.name.startswith("image.") and encoded in p.name
        ]
        if not matches:
            # Also match the raw filename inside saved optimizer dumps
            base = Path(url_path).name
            matches = [
                p
                for p in nxt.iterdir()
                if p.is_file() and p.name.startswith("image.") and base in p.name
            ]
        if not matches:
            return None
        matches.sort(key=lambda p: p.stat().st_size, reverse=True)
        return matches[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=5500)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), SnapshotHandler)
    print(f"Serving {ROOT} at http://{args.host}:{args.port}/", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
