# static-website-template

Template for small static sites built from blocks (see README.md). When this folder is copied into
a new site, rewrite this file for that site: audience, voice, palette, what must never appear.

- Blocks live in `blocks/YYYY-MM-name/` with `metadata.json` and `index.html`. After adding or
  editing one, run `python build.py`; `blocks.json` is committed and `run.sh` refuses a stale one.
- Categories and ordering live only in `site.json`; the page reads labels from `blocks.json`.
- Stdlib-only Python >= 3.9 (it runs under `python3 -I` on the host): no third-party imports,
  no 3.10+ syntax. No JS framework, no bundler.
- **Web code follows Modern Web Guidance** (plugin `modern-web-guidance@googlechrome`, local copy in
  `C:\tools\modern-web-guidance`): search and retrieve the relevant guide before writing HTML, CSS or
  client-side JS. In particular: landmarks and one `<h1>`, headings that never skip, lists for lists,
  link on the card title (not the whole card), text via `textContent` only, `rem` and logical
  properties, tokens through `light-dark()`, no global `*` resets, no inline handlers.
- **Browser support:** Baseline widely available without fallbacks. Newer features only as
  progressive enhancement that degrades to a working page.
- Response headers (CSP with Trusted Types, framing, permissions, HSTS) live in `.deployer/serve.py`.
  Loosen the CSP per need and on purpose (web fonts, embeds); never add `'unsafe-inline'` to scripts.
- Tests: `python -m unittest discover -s tests`, kept to a second or two. No GitHub Actions.
- Deployed with vps-deployer; `.deployer/` is the contract (`vps-deployer doctor .`), manifests
  live in `service-infra` (examples in `deploy/`).
- **Every block gets its own page**; cards never link straight to an external repository. Lead
  with why (the problem, the idea, what it deliberately is not), not how it is built.
- **Private work never discloses its tech stack, protocols, auth or security design.** Describe
  what it does and why. No stack names in summaries, tags, alt text or diagrams.
- Do not invent people, clients, numbers or contact details for a site's content.
