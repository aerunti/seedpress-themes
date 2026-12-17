#!/usr/bin/env python3
"""Build themes/<slug>.zip.hex from a source directory (SeedPress stored-ZIP)."""
import io
import pathlib
import re
import sys
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALLOWED_TEMPLATES = {
    "layout.html", "home.html", "page.html", "post.html", "blog.html",
    "archive.html", "search.html", "login.html", "forgot_password.html",
    "reset_password.html", "login_2fa.html", "contact.html", "style.css",
    "admin_editor.js", "admin_media.js", "favicon.svg",
}
SLUG_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def fail(msg):
    print("package-theme: FAIL - " + msg, file=sys.stderr)
    sys.exit(1)


def main():
    if len(sys.argv) != 3:
        fail("usage: package_theme.py <slug> <source-dir>")
    slug, src_arg = sys.argv[1], sys.argv[2]
    if not SLUG_RE.match(slug) or len(slug) > 64 or slug == "default":
        fail("invalid slug")
    src = pathlib.Path(src_arg)
    if not src.is_dir():
        fail("source directory not found: " + src_arg)
    files = []
    manifest = src / "theme.toml"
    if not manifest.is_file():
        fail("theme.toml missing in source directory")
    files.append(("theme.toml", manifest))
    tdir = src / "templates"
    if tdir.is_dir():
        for path in sorted(tdir.iterdir()):
            if path.is_file() and path.name in ALLOWED_TEMPLATES:
                files.append(("templates/" + path.name, path))
    for path in src.iterdir():
        if path.name == "theme.toml" or path.name == "templates":
            continue
        fail("disallowed file/dir in source: " + path.name)
    if tdir.is_dir():
        for path in tdir.iterdir():
            if path.name not in ALLOWED_TEMPLATES:
                fail("disallowed template file: " + path.name)
    if len(files) > 16:
        fail("more than 16 entries")
    buf = io.BytesIO()
    total = 0
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:
        for name, path in files:
            data = path.read_bytes()
            try:
                data.decode("utf-8")
            except UnicodeDecodeError:
                fail(name + " is not valid UTF-8 text")
            if len(data) > 60000:
                fail(name + " exceeds 60000 bytes")
            total += len(data)
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_STORED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    raw = buf.getvalue()
    if len(raw) > 262144:
        fail("ZIP package exceeds 256 KB")
    out_dir = ROOT / "themes"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / (slug + ".zip.hex")
    out.write_text(raw.hex() + "\n", encoding="utf-8")
    print(f"package-theme: wrote {out.relative_to(ROOT)} ({len(raw)} bytes zip, {total} bytes content)")


if __name__ == "__main__":
    main()
