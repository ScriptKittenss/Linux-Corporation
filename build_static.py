"""Turn the downloaded Next.js snapshot into a static site that can be hosted as files."""

from __future__ import annotations

import json
import re
from html import unescape
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlparse

ROOT = Path(__file__).resolve().parent

NEXT_SCRIPT_SRC = re.compile(
    r"<script\b[^>]*src=['\"][^'\"]*_next/static/[^'\"]*['\"][^>]*>\s*</script>",
    re.IGNORECASE,
)
NEXT_PRELOAD_SCRIPT = re.compile(
    r"<link\b[^>]*\bas=['\"]script['\"][^>]*>",
    re.IGNORECASE,
)
NEXT_FLIGHT = re.compile(
    r"<script\b[^>]*>(?:(?!</script>).)*__next_f(?:(?!</script>).)*</script>",
    re.IGNORECASE | re.DOTALL,
)
ATTR = re.compile(
    r"(?P<attr>href|src|srcset|imagesrcset|content)=(?P<q>['\"])(?P<val>.*?)(?P=q)",
    re.IGNORECASE,
)
TAG_RE = re.compile(r"<[^>]+>")
H1_RE = re.compile(r"<h1\b[^>]*>(.*?)</h1>", re.IGNORECASE | re.DOTALL)
BADGE_RE = re.compile(r"category-badge[^>]*>(.*?)</span>", re.IGNORECASE | re.DOTALL)

SKIP_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "#")


def strip_tags(value: str) -> str:
    text = TAG_RE.sub("", value)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def upload_files() -> list[Path]:
    folder = ROOT / "uploads"
    if not folder.is_dir():
        return []
    return [p for p in folder.iterdir() if p.is_file()]


UPLOADS = upload_files()


def match_upload(name: str) -> str | None:
    exact = ROOT / "uploads" / name
    if exact.is_file():
        return "/uploads/" + name
    stem = Path(name).stem
    hits = [p for p in UPLOADS if p.stem == stem or p.stem.startswith(stem) or stem.startswith(p.stem)]
    if not hits:
        hits = [p for p in UPLOADS if stem[:24] and stem[:24] in p.stem]
    if not hits:
        return None
    hits.sort(key=lambda p: (p.stem != stem, len(p.name)))
    return "/uploads/" + hits[0].name


def image_from_url(url: str) -> str | None:
    raw = unescape(url).strip()
    if not raw or raw.startswith("data:"):
        return None
    if "image.url_" in raw:
        if "url_2Fuploads_2F" in raw:
            filename = raw.split("url_2Fuploads_2F", 1)[1].split("_w_", 1)[0]
            return match_upload(filename) or "/uploads/" + filename
        if "logo.png" in raw:
            return "/logo.png"
    parsed = urlparse(raw)
    path = unquote(parsed.path or raw)
    query = parse_qs(parsed.query)
    if path.endswith("/_next/image") or path == "/_next/image":
        target = query.get("url", [""])[0]
        return image_from_url(target) if target else "/logo.png"
    if "logo.png" in path or path.endswith("/favicon.ico"):
        return "/logo.png"
    name = Path(path).name
    if "/uploads/" in path or path.startswith("uploads/"):
        return match_upload(name) or "/uploads/" + name
    return None


def page_href(path: str) -> str | None:
    path = unquote(path.split("?")[0].split("#")[0])
    if path.startswith("http://") or path.startswith("https://"):
        host = urlparse(path).netloc.lower()
        if host not in {"yunizolabs.shop", "www.yunizolabs.shop", "haroonlabs.shop", "www.haroonlabs.shop"}:
            return None
        path = urlparse(path).path or "/"
    if not path.startswith("/"):
        return None
    rel = path.lstrip("/")
    if rel.endswith("/index.html"):
        parent = rel[: -len("/index.html")]
        if (ROOT / f"{parent}.html").is_file() and not (ROOT / rel).is_file():
            return "/" + parent + ".html"
    if rel in {"", "index.html"}:
        return "/index.html"
    if (ROOT / rel).is_file():
        return "/" + rel.replace("\\", "/")
    if (ROOT / f"{rel}.html").is_file():
        return "/" + rel + ".html"
    trimmed = rel.rstrip("/")
    if (ROOT / f"{trimmed}.html").is_file():
        return "/" + trimmed + ".html"
    return None


def rewrite_one(raw: str, current: Path) -> str:
    value = unescape(raw).strip()
    if not value or value.startswith(SKIP_SCHEMES):
        return raw
    lower = value.lower()
    if lower.startswith("http") and "yunizolabs.shop" not in lower and "haroonlabs.shop" not in lower:
        return raw

    image = image_from_url(value)
    if image:
        return image

    parsed = urlparse(value)
    if parsed.scheme in {"http", "https"}:
        host = parsed.netloc.lower()
        if host not in {"yunizolabs.shop", "www.yunizolabs.shop", "haroonlabs.shop", "www.haroonlabs.shop"}:
            return raw
        base_path = parsed.path or "/"
        suffix = (("?" + parsed.query) if parsed.query else "") + (("#" + parsed.fragment) if parsed.fragment else "")
        mapped = page_href(base_path)
        if mapped:
            return mapped + suffix
        if base_path.startswith("/_next/") or base_path.startswith("/uploads/") or base_path.endswith("logo.png"):
            return base_path + suffix
        return raw

    # Resolve relative to the HTML file location, then map onto real pages.
    folder = current.parent.as_posix()
    base = "https://local/" if folder in {"", "."} else "https://local/" + folder.strip("/") + "/"
    joined = urljoin(base, value)
    joined_parsed = urlparse(joined)
    suffix = (("?" + joined_parsed.query) if joined_parsed.query else "") + (
        ("#" + joined_parsed.fragment) if joined_parsed.fragment else ""
    )
    image = image_from_url(joined_parsed.path)
    if image:
        return image
    mapped = page_href(joined_parsed.path)
    if mapped:
        return mapped + suffix
    path = joined_parsed.path
    if path.startswith("/_next/") or path.startswith("/uploads/"):
        return path + suffix
    if path.startswith("/"):
        local = ROOT / path.lstrip("/")
        if local.is_file():
            return path + suffix
    return raw


def rewrite_srcset(value: str, current: Path) -> str:
    parts = []
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        bits = chunk.split()
        url = rewrite_one(bits[0], current)
        if len(bits) > 1:
            parts.append(url + " " + " ".join(bits[1:]))
        else:
            parts.append(url)
    # Drop duplicate width entries that now point at the same file.
    seen = set()
    unique = []
    for part in parts:
        if part in seen:
            continue
        seen.add(part)
        unique.append(part)
    return ", ".join(unique)


def rewrite_attrs(html: str, current: Path) -> str:
    def repl(match: re.Match) -> str:
        attr = match.group("attr")
        quote = match.group("q")
        val = match.group("val")
        if attr.lower() in {"srcset", "imagesrcset"}:
            new = rewrite_srcset(val, current)
        elif attr.lower() == "content" and not (
            val.startswith("/") or val.startswith("http") or "yunizolabs" in val or "haroonlabs" in val or val.startswith("_next") or val.startswith("../")
        ):
            return match.group(0)
        else:
            new = rewrite_one(val, current)
        return f"{attr}={quote}{new}{quote}"

    return ATTR.sub(repl, html)


def strip_runtime(html: str) -> str:
    html = NEXT_SCRIPT_SRC.sub("", html)
    html = NEXT_PRELOAD_SCRIPT.sub("", html)
    html = NEXT_FLIGHT.sub("", html)
    return html


def inject_assets(html: str) -> str:
    snippet = '<link rel="stylesheet" href="/site.css"><script src="/site.js" defer></script>'
    if 'href="/site.css"' in html:
        return html
    if "</body>" in html:
        return html.replace("</body>", snippet + "</body>", 1)
    return html + snippet


def extract_catalog(html: str, slug: str) -> dict:
    name_match = H1_RE.search(html)
    name = strip_tags(name_match.group(1)) if name_match else slug
    badge = BADGE_RE.search(html)
    category = strip_tags(badge.group(1)) if badge else ""
    image = ""
    for src in re.findall(r'src="([^"]+)"', html):
        if "/uploads/" in src:
            image = src
            break
    prices = [int(n.replace(",", "")) for n in re.findall(r">PKR\s*([\d,]+)\s*<", html)]
    price = prices[0] if prices else 0
    desc = ""
    desc_match = re.search(r'<p class="text-xs sm:text-sm mt-2\.5[^"]*">(.*?)</p>', html)
    if desc_match:
        desc = strip_tags(desc_match.group(1))
    plans = []
    for block in re.findall(r"<button type=\"button\" class=\"p-3 rounded-xl border.*?</button>", html):
        label = re.search(r"text-xs font-bold[^>]*>(.*?)</span>", block)
        amount = re.search(r">PKR\s*([\d,]+)\s*<", block)
        duration = re.search(r"text-\[11px\][^>]*>(.*?)</span>", block)
        if label and amount:
            plans.append(
                {
                    "name": strip_tags(label.group(1)),
                    "price": int(amount.group(1).replace(",", "")),
                    "duration": strip_tags(duration.group(1)) if duration else "",
                }
            )
    category_slug = {
        "AI Tools": "ai-tools",
        "Video & Editing": "video-editing",
        "Image & Design": "image-design",
        "Voice & Audio": "voice-audio",
        "YouTube Automation": "youtube-automation",
        "SEO & Marketing": "seo-marketing",
        "Productivity": "productivity",
        "Other Tools": "other-tools",
    }.get(category, "")
    return {
        "name": name,
        "slug": slug,
        "href": f"/tools/{slug}.html",
        "image": image,
        "category": category,
        "categoryHref": f"/categories/{category_slug}.html" if category_slug else "/categories.html",
        "price": price,
        "blurb": desc,
        "plans": plans,
    }


def main() -> None:
    catalog = []
    pages = sorted(ROOT.rglob("*.html"))
    for path in pages:
        if "_next" in path.parts:
            continue
        html = path.read_text(encoding="utf-8", errors="ignore")
        html = strip_runtime(html)
        html = rewrite_attrs(html, path.relative_to(ROOT))
        html = inject_assets(html)
        path.write_text(html, encoding="utf-8")
        if path.parent.name == "tools":
            catalog.append(extract_catalog(html, path.stem))
        print(f"fixed {path.relative_to(ROOT)} bytes={len(html)} next={('__next_f' in html)}")

    catalog.sort(key=lambda item: item["name"].lower())
    (ROOT / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print("catalog", len(catalog))


if __name__ == "__main__":
    main()
