# static-website-template

![The listing page with a few example blocks](docs/listing-light.png)

A starting point for small websites made of **blocks**: one folder per thing, a page per folder,
and a single listing that ties them together. Clone it, delete the hello-world block, start
writing. No framework, no npm, no database, nothing on the server waiting for an interesting
request.

## Why static

Most websites don't need to think. A shelf of personal projects, a page for a one-person
consultancy, a handful of essays: they change when their owner changes them, a few times a month
at most, and in between every visitor gets exactly the same page. Building that page again for
each visit is work done for nobody.

Dynamic sites also come with a bill that arrives later. Every moving part, whether a runtime, a
plugin, a database or the admin panel nobody remembers adding, is one more thing to keep patched
and one more door for someone to try. And someone will try. Scanners don't sleep and don't get
bored, so a flaw that exists gets found eventually. The cheapest bug to fix is the one you never
wrote the code for.

So the rule here is an old one: keep it simple. **If a page can be static, it should be.**

That doesn't mean giving up on structure. You can still have modular content, validation, rules
about what goes where and a generated listing. They just move from the moment someone visits to
the moment you assemble the site. `build.py` does the thinking once, on your machine, checks every
block and writes plain files. The server's only job is to hand them out. If a block is broken you
hear about it from the build, not from a visitor.

<p>
  <img src="docs/listing-dark.png" alt="The same listing in the dark theme" width="64%">
  <img src="docs/listing-mobile.png" alt="The listing on a phone, filtered to projects" width="32%">
</p>

## Five minutes to a site

```sh
git clone --depth 1 https://github.com/anfit/static-website-template.git my-site
cd my-site && rm -rf .git && git init

python build.py                          # assemble blocks.json
python -m http.server 8000               # open http://localhost:8000
python -m unittest discover -s tests     # takes about a second
```

Then make it yours:

1. Rename the site in `index.html` (title, description, heading, footer).
2. Pick colours and a font at the top of `assets/style.css`. Each colour has a light and a dark
   value; everything else follows.
3. Choose categories and ordering in `site.json`.
4. Replace `blocks/2026-12-hello-world/` with your own blocks, run `python build.py`, commit.
5. Rewrite `CLAUDE.md` for the new site if you work with an assistant: who the site is for, how it
   speaks, what must never appear on it.

## Blocks

A block is a folder named `blocks/YYYY-MM-name/` (lowercase, hyphens) with a `metadata.json`, an
`index.html`, and whatever else its page needs: images, a PDF, a little demo.

```json
{
  "title": "Required",
  "summary": "Required, one or two sentences.",
  "category": "Required, one of the keys in site.json",
  "tags": ["optional"],
  "status": "optional badge, e.g. prototype",
  "date": "YYYY-MM (optional, defaults to the folder prefix)",
  "cover": "cover.jpg (optional, relative to the folder)",
  "link": "optional: another file in the folder, or an https:// URL",
  "order": 100,
  "hidden": false,
  "downloads": ["optional: files of other types to publish, e.g. data.csv"]
}
```

Folders starting with `_` or `.` are skipped, which makes them good for drafts. Every block gets
its own page, and the card on the listing links to it. That page is where you explain why the
thing exists; links to anything elsewhere go at its bottom.

![A block's own page](docs/block-page.png)

## site.json

```jsonc
{
  "sort": "date",          // "date": newest first; "order": by each block's "order", then name
  "group_by_year": true,   // year headings in the listing
  "categories": {"project": "Projects", "note": "Notes"}   // key -> label on cards and filters
}
```

Filter buttons show up once two or more categories are in use, and `#note` in the address
preselects one.

## Deploying

The repository root *is* the site. Drop it on any static host and it works, because
`blocks.json` is committed. Such a host publishes everything in the folder, though, including
`CLAUDE.md` and hidden blocks, so leave out whatever visitors shouldn't read.

For a VPS there is a tiny server in `.deployer/`: standard-library Python, loopback only, made to
sit behind nginx. It is written for [vps-deployer](https://github.com/anfit/vps-deployer) but
needs nothing from it. `run.sh` refuses to start when `blocks.json` is out of date, then copies
the public files (the page, the listing, `assets/` and the listed blocks) into a temporary folder and
serves only that, with `/health` for monitoring and no directory listings. Web pages, scripts, images,
fonts, PDFs and video are copied; any other file type must be the block's `link` or be named in its
`downloads`. Hidden blocks, drafts and everything else in the repository are never published. Set `SITE_REDIRECT_TO` on a
second instance to send `www` to the bare domain. Example manifests are in `deploy/`.

It also sends the headers a careful site sends: a Content Security Policy with Trusted Types,
no framing, a Permissions-Policy that turns off the camera and friends, cross-origin isolation
and HSTS. Scripts must come from the site itself. Inline `<style>` is allowed so a block page can
carry its own look. If you add web fonts or embeds, add their origins to `CSP` in
`.deployer/serve.py`, on purpose and one at a time.

There is no CI. The tests run in about a second, so run them before you push.

## The page itself

The HTML, CSS and JavaScript follow the core rules of
[Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance): proper landmarks and
headings, cards that read well with a screen reader, one set of colour tokens for light and dark,
respect for the phone's text-size setting, and a single small module script. Everything targets
features that are Baseline widely available, so there are no polyfills to carry around.

The listing needs JavaScript to draw itself. Each block's own page does not, so every piece of
content stays reachable without it.

## When static is the wrong answer

Some sites look like a pile of blocks and still aren't static. A private reading library, say,
where who may read what gets decided on every request, and some of the files must never leave
the server. That is a job for a small application with a login, not for this template. Use this
one when every page can be public, can be written once, and the only thing to assemble is the
listing.

## What's where

```
index.html, assets/      the listing page: style.css, app.js
blocks/YYYY-MM-name/     one folder per block: metadata.json, index.html, files
site.json                categories and ordering
blocks.json              written by build.py, committed
build.py                 assembles and validates blocks (standard library only)
.deployer/               run.sh, serve.py and the deploy contract
deploy/                  example deployment manifests (not shipped)
docs/                    the screenshots in this README (not shipped)
tests/                   unittest, about a second (not shipped)
```
