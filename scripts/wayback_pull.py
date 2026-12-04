"""Pull archived product pages of the vendor site from the Wayback Machine (public, read-only).

For every non-blog page, fetch the last capture before the 2024-02 redesign and the latest capture, raw (`id_`),
plus the images those pages reference under /img/. Output goes to artifacts/wayback/ (gitignored).
Polite: one request at a time with a delay; resumable (existing files are skipped).
"""
from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "wayback"
CDX = "https://web.archive.org/cdx/search/cdx"
DOMAIN = "www.rshift.jp"
RENEWAL = "20240219"
DELAY = 2.0
UA = "Mozilla/5.0 (research crawler; read-only)"


def get(url: str, tries: int = 4) -> bytes | None:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - retry any network error
            time.sleep(DELAY * (i + 2) * 2)
            last = e
    print(f"  give up {url}: {last}", file=sys.stderr)
    return None


def captures(path: str) -> list[tuple[str, str]]:
    q = urllib.parse.urlencode({"url": f"{DOMAIN}{path}", "fl": "timestamp,statuscode", "filter": "statuscode:200",
                                "collapse": "digest"})
    raw = get(f"{CDX}?{q}") or b""
    return [tuple(line.split()) for line in raw.decode().splitlines() if line.strip()]


def pages() -> list[str]:
    q = urllib.parse.urlencode({"url": f"{DOMAIN}/*", "fl": "original", "collapse": "urlkey",
                                "filter": ["statuscode:200", "mimetype:text/html"], "limit": "20000"}, doseq=True)
    raw = (get(f"{CDX}?{q}") or b"").decode()
    out = set()
    for u in raw.split():
        p = urllib.parse.urlsplit(u).path or "/"
        if "/blog/" in p or "/column" in p or "/news/" in p or "/wp-" in p or p.endswith("/embed") or "/feed" in p:
            continue
        if p.endswith(".php") or p.endswith("/"):
            out.add(p)
    return sorted(out)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    index_path = OUT / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    plist = pages()
    print(f"{len(plist)} candidate pages", flush=True)
    imgs: set[str] = set()
    for n, path in enumerate(plist, 1):
        caps = captures(path)
        time.sleep(DELAY)
        if not caps:
            continue
        before = [ts for ts, _ in caps if ts < RENEWAL]
        picks = {"pre2024": before[-1] if before else None, "latest": caps[-1][0]}
        entry = index.setdefault(path, {})
        for label, ts in picks.items():
            if not ts or entry.get(label) == ts:
                continue
            dest = OUT / "pages" / label / (path.strip("/").replace("/", "__") or "index")
            dest = dest.with_suffix(".html")
            if not dest.exists():
                body = get(f"https://web.archive.org/web/{ts}id_/https://{DOMAIN}{path}")
                time.sleep(DELAY)
                if not body:
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(body)
            entry[label] = ts
            html = dest.read_text(errors="ignore")
            for src in re.findall(r'src="([^"]+\.(?:png|jpe?g|gif|webp))', html):
                full = urllib.parse.urljoin(f"https://{DOMAIN}{path}", src)
                if urllib.parse.urlsplit(full).netloc == DOMAIN and "/img/" in full and "/blog/" not in full:
                    imgs.add(f"{ts}|{urllib.parse.urlsplit(full).path}")
        index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1))
        print(f"[{n}/{len(plist)}] {path} {picks}", flush=True)
    print(f"{len(imgs)} image refs", flush=True)
    got = 0
    for ref in sorted(imgs):
        ts, ipath = ref.split("|", 1)
        dest = OUT / "img" / ipath.lstrip("/")
        if dest.exists():
            continue
        body = get(f"https://web.archive.org/web/{ts}im_/https://{DOMAIN}{ipath}")
        time.sleep(DELAY)
        if body and not body.lstrip().startswith(b"<"):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(body)
            got += 1
    print(f"done: {len(index)} pages indexed, {got} images saved", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
