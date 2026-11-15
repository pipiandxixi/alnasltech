# alnasltech

The public product gallery for alnasltech, an independent software studio building tools for engineers. The site introduces **VibeDog** and **DiskPrune** and links visitors to their product websites or the Mac App Store.

## Run locally

No dependencies or build step. From this directory:

```sh
python3 -m http.server 4321 --bind 127.0.0.1
```

Open <http://127.0.0.1:4321/>. Serve the repository root: asset URLs are root-relative, so opening the HTML directly as a local file is not supported.

## Structure

```text
index.html                       Product gallery
404.html                         GitHub Pages error page
diskprune/
  index.html                     DiskPrune product page
  support/index.html             App Store support URL
  privacy/index.html             App Store privacy policy URL
assets/
  css/site.css                   Shared theme, layout and responsive styles
  js/site.js                     Progressive screenshot viewer
  images/
    brand/                       Studio mark and favicon
    products/vibedog/            VibeDog icon and actual product screenshot
    products/diskprune/          DiskPrune icon and redacted app screenshots
scripts/check_site.py             Offline document, link and sitemap checks
robots.txt
sitemap.xml
CNAME
.nojekyll
```

`output/` holds local design discussions and QA captures. It is ignored by Git and is not part of the website release.

## Design and behavior

- A fixed dark theme, neutral surfaces, restrained ice-blue accents and monospaced metadata.
- Alternating product rows on desktop: VibeDog image left/content right, then DiskPrune content left/image right. At 900px and below, each product reads as introduction and features, followed by its image. System fonts and local assets keep the site self-contained.
- Main product links open the product website or the Mac App Store. Internal pages stay in the current tab.
- Screenshots open a native dialog with a close button, Escape support and focus restoration. With JavaScript disabled, they remain direct image links. Command/Ctrl-click still opens an image in a new tab.
- The support FAQ uses native disclosure elements and works without JavaScript.
- No analytics, third-party fonts, embedded services or runtime dependencies.

## Add a product

1. Add its approved icon and screenshots under `assets/images/products/<slug>/`.
2. Copy a `.product-row` in `index.html`. Update the product name, unique heading ID, platform, description, key features, screenshot and primary destination. Keep `.product-content` before `.product-visual` in the HTML for a consistent reading order; CSS alternates their desktop placement automatically.
3. Use a product website as the main destination when one exists. For App Store apps, link directly to the listing and optionally create `<slug>/index.html` for a local product page.
4. Give new local pages a title, description, canonical URL, shared header/footer and an entry in `sitemap.xml`. Keep existing support and privacy URLs stable.
5. Add new page paths to `scripts/check_site.py`, then run the checks and inspect desktop/mobile layouts.

## Verify

```sh
python3 scripts/check_site.py
node --check assets/js/site.js
```

The checker validates each page's basic document structure, metadata, unique IDs, image alternatives/dimensions, local resources, anchor links, new-tab link attributes, structured data and sitemap coverage. It does not contact external sites or replace browser QA.

## Search metadata

Indexable pages have unique titles and descriptions, self-referencing canonical URLs, crawlable HTML content and a shared favicon. The homepage supplies `WebSite` and `Organization` JSON-LD; DiskPrune pages supply `BreadcrumbList` data matching the visible navigation. `robots.txt` points to a sitemap containing the four canonical pages. The error page is marked `noindex` and is served with HTTP 404 by GitHub Pages.

The canonical domain remains `https://alnasltech.com/`, matching the existing Pages configuration and the redirect from `www`. PNG favicon and Apple touch icon assets are raster exports of the site-native SVG mark. App ratings and reviews are not supplied, so the site does not fabricate `SoftwareApplication` rich-result ratings.

The implementation follows [Google's SEO starter guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide), [site-name guidance](https://developers.google.com/search/docs/appearance/site-names), [breadcrumb guidance](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb) and [sitemap guidance](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap). Index coverage and field performance require separate verification in Search Console; a successful deployment does not establish indexing.

## Publishing

The repository root is ready for the existing GitHub Pages deployment; `.nojekyll` keeps it buildless. `CNAME` retains `alnasltech.com`. GitHub Pages currently redirects `www.alnasltech.com` to that canonical domain. Implementation, commit/push and production publication are separate actions.

Preserve the DiskPrune App Store support and privacy URLs when changing the site. The privacy policy's substantive text and update date are unchanged by this redesign.

## Asset sources

VibeDog's icon and Hono dependency screenshot come from the product's `codegov` repository (`apps/web/public/`). DiskPrune's icon and screenshots come from its app project; screenshots use the existing redacted exports. All displayed interfaces are actual product captures. The studio mark and favicon are site-native SVG assets.

## Product content sources

The homepage's feature descriptions were checked against the live VibeDog documentation and the Apple listing on November 14, 2026:

- [VibeDog Getting started](https://vibedog.alnasltech.com/docs/user/getting-started): repository exploration, PR evidence cards, agent-ready findings and CLI queries/checks.
- [VibeDog PR review guide](https://vibedog.alnasltech.com/docs/user/pr-review): structural review findings and their evidence. Keep descriptions scoped to implemented analysis.
- [DiskPrune on the Mac App Store](https://apps.apple.com/us/app/diskprune/id6826311861): AI models, coding assistant files, development leftovers, disk exploration, reviewed cleanup, local scanning and trial/purchase terms.

Product capabilities and commercial terms should be rechecked against those sources when the homepage copy changes.
