# Catalogue editor

The public site is static. The editor is not in the published `frontend/` folder. Open `tools/catalog-editor/catalog.html` through a local server whose root is the repository, so its links into `frontend/` resolve. The old public address `/admin/catalog.html` is a noindex stub with no editor and no catalogue data. `robots.txt` still disallows `/admin/`.

## What Shannon does

1. Open `tools/catalog-editor/catalog.html` on a local server rooted at the repository. Do not publish that folder with the website.
2. Choose **Shannon's catalogue**, **Autobahn items**, or **Supercheap Auto items**.
3. Search, filter by category, subcategory and section, and page through 24 rows at a time.
4. Add, edit, remove or reorder parts. The live preview uses the same card as the public site.
5. The draft autosaves in that browser only (`localStorage`). The live pages do not change.
6. Click **Download catalog.json** (or `autobahn.json` / `supercheap-auto.json`).
7. Send the file to your assistant. They commit it only after you say it is OK.

## What the assistant does

For Shannon's catalogue, from the repo root:

```bash
python3 scripts/generate_catalog.py --apply path/to/catalog.json
```

That splits the download back into `frontend/catalog/` (small category files plus one file per Performance subcategory). Commit those files. Do not commit a draft that Shannon has not approved.

Autobahn and Supercheap Auto downloads replace `frontend/builders/autobahn.json` and `frontend/builders/supercheap-auto.json`.

Re-running `python3 scripts/generate_catalog.py` with no arguments rebuilds the example Performance catalogue and resets the small Chopper, Harley-Davidson, Holley and Car parts sets. Do not run that over Shannon's edited files unless she wants the generated examples back.

`python3 scripts/generate_catalog.py --vehicles-only` rewrites the example Japanese and Ford catalogues under `frontend/catalog/vehicles/` and the planner generation rows in `frontend/vehicle-generations.js`. Those cards are placeholders. They are not checked fitment. The command does not rewrite `commodore.json` or the Performance files. A full regenerate and `--apply` keep the `exampleCatalogues` block on `index.json` so those files stay out of the checked category list.

## Bulk delete

**Delete generated examples in this filter** removes parts marked `example: true` and `generated: true` in the current search and filters. The hand-seeded Chopper, Harley-Davidson, Holley and Car parts sets are examples but not generated, so they stay unless removed one by one. Nothing is published until the download is committed.

## Prices and photos

Every generated part has `"example": true`. The public pages say **Example pricing** and that the figures are not a quote. Photos are one shared SVG per subcategory under `frontend/catalog/placeholders/`, not one image per part.

## A direct save is a separate decision

A password-protected button that writes straight to the live site needs a small backend or a headless CMS. This repo does not add that, and it does not touch the existing API. Whether to add one later is Shannon's decision.
