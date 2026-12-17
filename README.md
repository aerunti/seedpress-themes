# seedpress-themes

Community theme registry for [SeedPress](https://github.com/aerunti/seed-press).
Themes are **submitted by pull request**; after review and merge they become
available in SeedPress at `/admin/themes?marketplace=1` (the registry URL is
configurable as `theme_registry_url`, defaulting to this repository's
`registry.json` raw URL).

SeedPress themes are static template/style packages restricted to the SeedPress
template allowlist: there is no server-side code, remote script loading or
arbitrary file access. Installed themes go through the same stored-ZIP
validation as local uploads.

## Submit a theme

1. Create a source directory with `theme.toml` and optional `templates/`
   overrides. Required `theme.toml` fields are double-quoted or single-quoted
   strings:

   ```toml
   name = "My Theme"
   version = "1.0.0"
   description = "Short description of the theme"
   ```

   Allowed templates: `layout.html`, `home.html`, `page.html`, `post.html`,
   `blog.html`, `archive.html`, `search.html`, `login.html`,
   `forgot_password.html`, `reset_password.html`, `login_2fa.html`,
   `contact.html`, `style.css`, `admin_editor.js`, `admin_media.js`,
   `favicon.svg`.

2. Package the theme. SeedPress fetches registry packages as UTF-8 text, so the
   registry stores the stored/uncompressed ZIP as lowercase hex in
   `themes/<slug>.zip.hex` (same format as SeedPress local theme upload):

   ```sh
   seed tools/package_theme.sd my-theme my-theme
   ```

   Arguments are `slug` and source directory (run from the repository root; `seed` is the Seed toolchain launcher, or compile with `seedc tools/package_theme.sd package_theme`). Limits enforced by the packager,
   `tools/validate.sd` and SeedPress:
   - decoded ZIP ≤ 256 KB, ≤ 16 entries, stored/uncompressed entries only
     (`ZIP_STORED`), UTF-8 file contents, each file ≤ 60,000 bytes.
   - Allowed entries: `theme.toml` and `templates/<name>` from the allowlist
     above; no path traversal (`..`), backslashes, leading `/`, duplicate
     entries or NUL bytes.
   - `slug` is lowercase ASCII letters, digits and hyphens (1..64 chars, no
     leading/trailing hyphen, not `default`).

3. Add an entry to `registry.json` (keep the array sorted by slug):

   ```json
   {
     "version": 1,
     "themes": [
       {
         "slug": "my-theme",
         "name": "My Theme",
         "version": "1.0.0",
         "description": "Short description of the theme",
         "zip": "https://raw.githubusercontent.com/aerunti/seedpress-themes/main/themes/my-theme.zip.hex"
       }
     ]
   }
   ```

   `name`, `version` and `description` must match `theme.toml`. The `zip` URL
   must be HTTPS and match the exact raw URL for
   `themes/<slug>.zip.hex` in this repository. To inspect a package, run
   `xxd -r -p themes/<slug>.zip.hex > /tmp/<slug>.zip`.

4. Run the validator and make sure it passes:

   ```sh
   seed tools/validate.sd
   ```

5. Open a pull request adding `themes/<slug>.zip.hex`, the `registry.json`
   entry and a short description/preview of the theme. Maintainers review
   theme markup/CSS/JS before merge; do not include third-party trackers,
   external scripts, credentials, or content you do not have rights to
   distribute.

## How SeedPress consumes it

- `theme_registry_url` in `/admin/settings` defaults to
  `https://raw.githubusercontent.com/aerunti/seedpress-themes/main/registry.json`.
  It must be HTTPS (HTTP is accepted only for `127.0.0.1`/`localhost` for
  local testing); an empty value disables the marketplace.
- `/admin/themes?marketplace=1` fetches and lists valid registry entries.
- `install_remote` (CSRF-protected, `cms.settings`) downloads the entry's
  `.zip.hex` from the **same host and scheme** as the registry URL (≤ 524,288
  hex chars = 256 KB zip), validates it with the SeedPress stored-ZIP
  allowlist, writes `themes/<slug>/`, and audits `theme.install_remote`.
  Activation remains a separate admin action.

## License

MIT — see [LICENSE](LICENSE). Submitted themes must be distributable under a
compatible open-source license.
