# ShopTheBuild frontend notes

The public site is ShopTheBuild. Contact email is hello@shopthebuild.com.au. Canonical URLs use https://www.shopthebuild.com.au. Hostnames and storage keys below that still say modmate are internal or historical and were left in place so lookups, saved builds and form payloads keep working.

Updated copy of the earlier static frontend at `https://modmate-australia.jaymonengineering.chatgpt.site/`. Built 28 November 2026.

No source repository was found on the box. The live site exposes its HTML, CSS, JS and the workshop image as static files, so those were mirrored faithfully, then only the three requested features were added. Invited Melbourne workshops from `melbourne_workshops.csv` are **not** included. There was no `applicants.csv` (no confirmed opt-ins).

## 1. Mobile menu

The original CSS hid `nav` entirely under 850px, with no hamburger, so Workshops, List your workshop and other links were unreachable except by scrolling.

- A menu button is visible only under about 850px (`aria-expanded`, `aria-controls="site-nav"`, label Open/Close menu).
- Escape closes the menu; Tab is trapped while it is open; tapping a nav link or clicking outside closes it.
- The menu resets if the viewport grows past 850px.
- Desktop layout is unchanged: inline nav, button hidden (verified at 1280px).
- The same menu was added to the three build-guide pages.
- A Contact item was added to the nav so the new form is reachable.

## 2. Workshop directory

The old “Find a local specialist” block only built a Google Maps search. It is now a real directory driven by `workshops.json`.

- Shipped `workshops.json` has `"status": "placeholder"` and an empty `workshops` array, so the live-ready default is: **“Directory launching soon — workshops are joining now”** plus a **List your workshop** button to `#list-workshop`.
- Filters (suburb/postcode and specialty) appear automatically once there is at least one listing, and results update as you type or change specialty.
- `workshops.sample.json` has **three obviously fictional** example shops (names include “SAMPLE — not a real workshop”, suburbs such as Exampletown / Demo Bay / Sampleville). When that file is loaded, a banner says the listings are not real.

**Privacy:** The 50 Melbourne workshops in `/workspace/modmate/melbourne_workshops.csv` were only invited and have not agreed to be listed. They were not copied into this directory. `/workspace/modmate/applicants.csv` was not present, so no opted-in workshops could be published.

**How to switch data**

1. To preview the demo cards locally, in `site-v2.js` change  
   `const WORKSHOPS_DATA_URL = 'workshops.json';`  
   to  
   `const WORKSHOPS_DATA_URL = 'workshops.sample.json';`
2. For real listings, put only **opted-in, approved** workshops into `workshops.json` (same field shape as the sample file: `name`, `suburb`, `state`, `postcode`, `specialty`, `summary`) and set `"status": "live"`. Keep `WORKSHOPS_DATA_URL` pointing at `workshops.json`.
3. Do not paste the invitation CSV into `workshops.json`.

The detailed “Apply for Basic / Featured / Premium” form is unchanged in layout. Its submit no longer jumps straight to a raw `mailto:` from `app.js`; it uses the same send helper as the contact form (see below).

## 3. Contact / reply form

A new `#contact` section includes name, email, message, and an optional enquiry type (driver / workshop). Footer **Contact** now goes to this section instead of `mailto:`.

- Accessible labels, `aria-invalid` / field errors, and a form-level status message.
- Client-side validation before send (required name, valid email, required message).
- Honeypot field (`company_website`, visually hidden). If a bot fills it, the UI shows a generic success and nothing is sent.
- `FORM_ENDPOINT` is at the top of `site-v2.js` and is currently `''`. When it is set, the form `POST`s JSON. When it is unset, it falls back to opening a pre-filled email to **hello@shopthebuild.com.au** and shows a success note telling the user to press Send in their email app.
- No Formspree (or other) account was created.

**Form endpoint options (for Shannon to choose later)**

- **Formspree or Basin:** Create a form, then set `FORM_ENDPOINT` to that service’s endpoint URL. Check their docs for any extra fields they expect; the payload is JSON (`source`, `name`, `email`, `enquiryType`, `message`, `sentAt`).
- **Cloudflare Worker:** A small Worker can accept the POST, validate, and email or store the message. Point `FORM_ENDPOINT` at the Worker URL.
- **Existing Render API:** Add a `POST /contact` (and optionally `/workshop-application`) route on `modmate-motorweb-uat.onrender.com`, allow CORS from the real frontend origin, then set `FORM_ENDPOINT` to that URL. Remember the current Render service is an API, not the website.

Workshop applications use the same helper and payload `source: "modmate-workshop-application"`.

## Files added or changed

| File | Role |
| --- | --- |
| `index.html` | Menu button, directory markup, contact form; Cloudflare challenge script removed |
| `guides/*.html` | Same menu; challenge script removed |
| `app.js` | Google Maps helpers are skipped if those old fields are absent |
| `site-v2.css` / `site-v2.js` | New menu, directory and form behaviour |
| `workshops.json` | Empty placeholder directory (default) |
| `workshops.sample.json` | Fictional demo listings |
| `favicon.svg` | Simple “M” mark (live site had no favicon; `/favicon.ico` was 404) |

Original mirrored CSS/JS/image (`styles.css`, `theme.css`, `workshops.css`, `app.js`, `vehicle-catalogue.js`, `workshop-build.webp`, and so on) are otherwise kept.

## Limitations

- This is a **mirror of public static assets**, not a git checkout. There is no official repo on this machine.
- The Cloudflare bot-challenge script at the end of the live HTML was **stripped** (it is injected at the edge, not part of the site source, and would 404 locally).
- Google Fonts are still loaded from `fonts.googleapis.com` / `fonts.gstatic.com` (not bundled).
- `sitemap.xml` and `robots.txt` still name the `chatgpt.site` preview host; update them when a real domain is chosen.
- `motorweb-config.js` points vehicle lookup at `https://modmate-motorweb-uat.onrender.com/api/motorweb/lookup`. The API currently allows only the MotorWeb test vehicles, and its CORS header still allows only the ChatGPT site origin, so a browser on any other origin cannot read the response until that header is updated.
- No original favicon/source logo files existed to copy; the new SVG is a simple stand-in.
- Lighthouse was run against a **local** Python static server, so timings and cache hints are not directly comparable to the Cloudflare-hosted live site.

## Deploy (only after Shannon confirms)

This copy was **not** deployed.

1. **Who hosts the live frontend?** The current URL is a ChatGPT published site: `modmate-australia.jaymonengineering.chatgpt.site`. Access likely sits with whoever published it under the `jaymonengineering` ChatGPT/OpenAI site account (not Render). Shannon needs that login, or to move the files to www.shopthebuild.com.au.
2. **Do not publish until** she has chosen a form endpoint (or is happy with the mailto fallback), a production domain, and — when available — real opted-in workshop data in `workshops.json`.
3. Upload this `site-v2` folder (or its files) to that host / domain. Keep `FORM_ENDPOINT` empty until the chosen backend is ready. Leave `WORKSHOPS_DATA_URL` on `workshops.json` (not the sample file) for production.
4. Vehicle lookup is wired to the Render API. There is still no contact route, so leave `FORM_ENDPOINT` empty. Browser lookups from a new origin stay blocked until `app.py` allows that origin.

## How to preview locally

```bash
cd frontend
python3 -m http.server 8765
# open http://127.0.0.1:8765/
```
