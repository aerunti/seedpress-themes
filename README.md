# seedpress-themes

Community theme registry for [SeedPress](https://github.com/aerunti/seed-press).
Themes are **submitted by pull request**; after review and merge they become
available in SeedPress at `/admin/themes?marketplace=1` (the registry URL is
configurable as `theme_registry_url`, defaulting to this repository's
`registry.json` raw URL).

SeedPress themes are static template/style packages compiled into the SeedPress
package allowlist; there is no server-side code, remote script loading or
arbitrary file access. Reviewed themes are installed by SeedPress through the
same validation used for local ZIP upload.

## Submit a theme

1. Create the package directory content (`theme.toml` plus optional
   `templates/` overrides). Required `theme.toml` fields are double-quoted or
   single-quoted strings:

   ```toml
   name = "My Theme"
   version = "1.0.0"
   description = "Short description of the theme"
   ```

2. Build a **stored (uncompressed) ZIP** containing `theme.toml` at the root and
   optional allowlisted files under `templates/`:

   ```sh
   zip -0 -X -r themes/my-theme.zip theme.toml templates
   ```

   Limits (enforced by SeedPress and `tools/validate.py`):
   - ZIP size ≤ 256 KB, ≤ 16 entries, stored/uncompressed entries only
     (`ZIP_STORED`), UTF-8 file contents, each file ≤ 60,000 bytes.
   - Allowed entries: `theme.toml` and
     `templates/<name>` where `<name>` is one of `layout.html`, `home.html`,
     `page.html`, `post.html`, `blog.html`, `archive.html`, `search.html`,
     `login.html`, `forgot_password.html`, `reset_password.html`,
     `login_2fa.html`, `contact.html`, `style.css`, `admin_editor.js`,
     `admin_media.js`, `favicon.svg`.
   - Rejected: path traversal (`..`), backslashes, leading `/`, duplicate
     entries, NUL bytes, compression methods other than stored, missing
     `theme.toml`, or a slug that is already in the registry.

3. Add `themes/<slug>.zip` and an entry to `registry.json`:

   ```json
   {
     "version": 1,
     "themes": [
       {
         "slug": "my-theme",
         "name": "My Theme",
         "version": "1.0.0",
         "description": "Short description of the theme",
         "zip": "https://raw.githubusercontent.com/aerunti/seedpress-themes/main/themes/my-theme.zip"
       }
     ]
   }
   ```

   `slug` is lowercase ASCII letters, digits and hyphens (1..64 chars, no
   leading/trailing hyphen, not `default`). `name`, `version` and `description`
   must match `theme.toml`. The `zip` URL must use HTTPS and match the exact
   raw URL for `themes/<slug>.zip` in this repository.

4. Run the validator and make sure it passes:

   ```sh
   python3 tools/validate.py
   ```

5. Open a pull request adding the ZIP, the `registry.json` entry and a short
   description/preview of the theme. Maintainers review theme markup/CSS/JS
   before merge; do not include third-party trackers, external scripts,
   credentials, or content you do not have rights to distribute.

## How SeedPress consumes it

- `theme_registry_url` in `/admin/settings` defaults to
  `https://raw.githubusercontent.com/aerunti/seedpress-themes/main/registry.json`.
  It must be HTTPS (HTTP is accepted only for `127.0.0.1`/`localhost` for
  local testing); an empty value disables the marketplace.
- `/admin/themes?marketplace=1` fetches and lists valid registry entries.
- `install_remote` (CSRF-protected, `cms.settings`) downloads the entry's ZIP
  from the **same host and scheme** as the registry URL (≤ 256 KB), validates
  it with the SeedPress stored-ZIP allowlist, writes `themes/<slug>/`, and
  audits `theme.install_remote`. Activation remains a separate admin action.

## License

MIT — see [LICENSE](LICENSE). Submitted themes must be distributable under a
compatible open-source license.
