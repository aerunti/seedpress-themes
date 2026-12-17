#!/usr/bin/env python3
"""Validate registry.json and every themes/<slug>.zip.hex package."""
import io
import json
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
HEX_URL = "https://raw.githubusercontent.com/aerunti/seedpress-themes/main/themes/%s.zip.hex"


def fail(msg):
    print("validate-themes: FAIL - " + msg, file=sys.stderr)
    sys.exit(1)


def toml_field(text, key):
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        name, raw = line.split("=", 1)
        if name.strip() != key:
            continue
        raw = raw.strip()
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'":
            raw = raw[1:-1]
        return raw
    return ""


def entry_allowed(name):
    if name == "theme.toml":
        return True
    if not name.startswith("templates/"):
        return False
    rest = name[len("templates/"):]
    return 1 <= len(rest) <= 80 and rest in ALLOWED_TEMPLATES


def validate_theme(entry, hex_path):
    slug = entry["slug"]
    if not hex_path.is_file():
        fail(f"{slug}: missing {hex_path.relative_to(ROOT)}")
    text = hex_path.read_text(encoding="utf-8").strip()
    if not text or len(text) > 524288 or len(text) % 2 != 0:
        fail(f"{slug}: hex package must contain 1..524288 even-length hex chars")
    if any(c not in "0123456789abcdefABCDEF" for c in text):
        fail(f"{slug}: hex package contains non-hex characters")
    try:
        raw = bytes.fromhex(text)
    except ValueError as exc:
        fail(f"{slug}: invalid hex ({exc})")
    if len(raw) == 0 or len(raw) > 262144:
        fail(f"{slug}: decoded ZIP size {len(raw)} outside 1..262144 bytes")
    try:
        zf = zipfile.ZipFile(io.BytesIO(raw), "r")
    except zipfile.BadZipFile as exc:
        fail(f"{slug}: invalid ZIP ({exc})")
    with zf:
        infos = zf.infolist()
        if not infos:
            fail(f"{slug}: ZIP has no entries")
        if len(infos) > 16:
            fail(f"{slug}: ZIP has {len(infos)} entries (max 16)")
        seen = set()
        manifest = None
        for info in infos:
            name = info.filename
            if not name or len(name) > 120 or "\x00" in name:
                fail(f"{slug}: invalid entry name")
            if name in seen:
                fail(f"{slug}: duplicate entry {name}")
            seen.add(name)
            if ".." in name or "\\" in name or name.startswith("/") or not entry_allowed(name):
                fail(f"{slug}: disallowed entry {name}")
            if info.compress_type != zipfile.ZIP_STORED:
                fail(f"{slug}: entry {name} is compressed (use ZIP_STORED)")
            if info.file_size > 60000:
                fail(f"{slug}: entry {name} exceeds 60000 bytes")
            try:
                text_data = zf.read(info).decode("utf-8")
            except Exception as exc:
                fail(f"{slug}: cannot read {name} ({exc})")
            if name == "theme.toml":
                manifest = text_data
        if manifest is None:
            fail(f"{slug}: theme.toml missing from ZIP")
        tname = toml_field(manifest, "name")
        tversion = toml_field(manifest, "version")
        tdesc = toml_field(manifest, "description")
        if not (1 <= len(tname) <= 120 and 1 <= len(tversion) <= 40 and len(tdesc) <= 500):
            fail(f"{slug}: invalid theme.toml name/version/description")
        if (tname, tversion, tdesc) != (entry["name"], entry["version"], entry["description"]):
            fail(f"{slug}: registry name/version/description must match theme.toml")


def main():
    reg_path = ROOT / "registry.json"
    if not reg_path.is_file():
        fail("registry.json missing")
    try:
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"registry.json invalid JSON ({exc})")
    if not isinstance(reg, dict) or reg.get("version") != 1:
        fail("registry.json must be an object with version: 1")
    themes = reg.get("themes")
    if not isinstance(themes, list):
        fail("registry.json themes must be a list")
    seen = set()
    for entry in themes:
        if not isinstance(entry, dict):
            fail("registry.json entry must be an object")
        for key in ("slug", "name", "version", "description", "zip"):
            if not isinstance(entry.get(key), str):
                fail(f"registry.json entry missing string field {key}")
        slug = entry["slug"]
        if not SLUG_RE.match(slug) or len(slug) > 64 or slug == "default":
            fail(f"{slug!r}: invalid slug")
        if slug in seen:
            fail(f"{slug}: duplicate slug in registry.json")
        seen.add(slug)
        if not (1 <= len(entry["name"]) <= 120):
            fail(f"{slug}: invalid name")
        if not (1 <= len(entry["version"]) <= 40):
            fail(f"{slug}: invalid version")
        if len(entry["description"]) > 500:
            fail(f"{slug}: description too long")
        expected = HEX_URL % slug
        if entry["zip"] != expected:
            fail(f"{slug}: zip URL must be {expected}")
        validate_theme(entry, ROOT / "themes" / (slug + ".zip.hex"))
    themes_dir = ROOT / "themes"
    if themes_dir.is_dir():
        for path in sorted(themes_dir.iterdir()):
            if path.is_file() and path.name.endswith(".zip.hex") and path.name[:-8] not in seen:
                fail(f"unregistered theme package: {path.relative_to(ROOT)}")
    print(f"validate-themes: OK ({len(seen)} theme(s))")


if __name__ == "__main__":
    main()
