# The Road to Mount Doom

A personal training ledger with a Middle-earth frame: every run and every ride
counted against the 2,863 km road from Hobbiton to the fires of Orodruin.

Static HTML, hand-written CSS, vanilla JavaScript. No build step, no framework,
no dependencies. Python is used only to pull activities from Strava, write a
single JSON file, and optionally prepare the oath illustrations.

```
.
├── index.html                 markup shell (no data baked in)
├── manifest.json              PWA manifest
├── sw.js                      service worker (network-first)
├── css/style.css              all styling
├── js/
│   ├── journey.js             route geometry + waypoints (map coordinates)
│   └── app.js                 renders everything from data/data.json
├── data/
│   ├── data.json              generated — the only source of numbers
│   └── oaths.json             monthly oath names, targets and art
├── assets/
│   ├── map.webp / map.jpg     2000 px map (see licensing note)
│   ├── oaths/                 one illustration per monthly oath
│   ├── icon.svg               favicon / brand mark
│   ├── icon-192.png            PWA icons
│   ├── icon-512.png
│   ├── icon-180.png           Apple touch icon
│   └── og.jpg                 1200×630 social card
├── .github/workflows/
│   └── update.yml             scheduled Strava refresh
└── scripts/
    ├── update_strava.py       builds data/data.json from the API
    ├── import_strava_csv.py   builds it from a bulk export (no credentials)
    ├── make_oath_image.py     converts oath art to web-sized WebP
    └── authorize_strava.py    one-time: gets a refresh token
```

## Run it locally

ES modules need to be served over HTTP — opening `index.html` from disk will
fail on the `fetch` for the data file.

```powershell
python -m http.server 8123
# then open http://127.0.0.1:8123/
```

With no Strava credentials, generate demo data first:

```powershell
python scripts/update_strava.py --sample
```

## Connect Strava

Two ways in. The API is best for keeping the ledger current; the bulk export is
best for seeding your whole history without creating an API app.

### Option A — one-off import of your Strava archive

1. Strava → **Settings → My Account → Download or Delete Your Account → Request
   Your Archive**. The email can take a few hours.
2. Unzip it and point the importer at `activities.csv`:

   ```powershell
   python scripts/import_strava_csv.py "C:\path\to\activities.csv"
   ```

   No credentials are needed. Distance units are auto-detected (Strava writes
   metres), and the CSV is gitignored so your history stays local.
3. The importer prints the totals. They should match your all-time Strava
   figures — if they do, the whole ledger is real.

You can seed from a CSV now and switch to the API later; both go through the
same aggregation, so the numbers agree.

### Option B — the API

1. Create an API application at <https://www.strava.com/settings/api>.
   Set the "Authorization Callback Domain" to `localhost`.
2. Copy your Client ID and Client Secret into a `.env` file at the repo root:

   ```
   STRAVA_CLIENT_ID=12345
   STRAVA_CLIENT_SECRET=abcdef0123456789
   ```

3. Get a refresh token (one time only — it does not expire):

   ```powershell
   python scripts/authorize_strava.py
   ```

   It opens a Strava consent page, catches the redirect on localhost, and
   prints the refresh token to add to `.env`.

4. Build the real ledger:

   ```powershell
   python scripts/update_strava.py
   ```

## Keeping it current

`.github/workflows/update.yml` runs the script every morning and commits the new
`data/data.json`. Add the three values as repository secrets
(`STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, `STRAVA_REFRESH_TOKEN`) and it runs
without you touching it. If another repo already stores them as `CLIENT_ID`,
`CLIENT_SECRET` and `REFRESH_TOKEN`, the workflow accepts those names too.

To run it by hand: **Actions → Update ledger → Run workflow**.

## Install it as an app

The site is a PWA — `manifest.json` plus a service worker (`sw.js`).

- **Android / Chrome:** browser menu → **Install app**
- **iPhone / iPad (Safari):** Share → **Add to Home Screen**
- **Desktop Chrome / Edge:** the install icon in the address bar

The worker is network-first: online it always fetches the current files and
refreshes the cache; offline it serves the last good copy. **There is no cache
version to bump.** Commit and push; the next load picks it up. The daily ledger
update needs no action at all.

## Deploy to GitHub Pages

```powershell
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<you>/road-to-mount-doom.git
git push -u origin main
```

Then **Settings → Pages → Source: Deploy from a branch → main / (root)**.

Two things to update in `index.html` once you know the URL:

- `og:image` — social scrapers need an absolute URL
  (`https://<you>.github.io/road-to-mount-doom/assets/og.jpg`).
- Add a `<link rel="canonical">` if you attach a custom domain.

## How the data works

`data/data.json` is the only place the page reads numbers from. (The monthly
oath names and targets come from `data/oaths.json`, and the script copies those
targets into `data.json` as `goals.month`.) The page has no totals written into
the markup, so a failed update can never leave the site contradicting itself —
the worst case is that everything shows yesterday's figures.

```jsonc
{
  "generated_at": "2026-11-24T16:40:00+00:00",
  "source": "strava",              // or "sample"
  "journey": { "start": "2026-11-17", "goal_km": 2863, "km": 71.2 },
  "quote":   { "text": "Courage is found in unlikely places.", "author": "Gildor" },
  "totals":  { "foot": {…}, "wheel": {…}, "all": {…} },
  "periods": { "week": {…}, "month": {…} },
  "goals":   { "month": { "foot_km": 70, "wheel_km": 200 } },
  "records": [ { "label": "Longest run", "value": 32.1, "unit": "km", … } ],
  "streak":  { "current": 3, "longest": 9 },
  "weeks":   [ { "start": "2026-09-07", "foot_km": 18.2, … } ],  // 12, oldest first
  "activities": [ { "date": "2026-11-23", "sport": "foot", "km": 5.0, … } ]
}
```

`journey.km` is the sum of foot **and** wheel distance since `journey.start` —
the road counts both. Change `JOURNEY_START` in `scripts/update_strava.py` to
reset the challenge.

`totals.foot` counts every activity Strava classifies as foot-based — runs,
trail runs, virtual runs, walks and hikes. Strava's own `all_run_totals`
excludes walks, so a foot total here can be slightly higher than the run-only
figure. Remove `Walk`/`Hike` from `FOOT_TYPES` in the script if you want
run-only totals.

The weekly cards read `periods.week` (distance, ascent and moving time per
sport); the monthly oaths read `periods.month`. Each month's oath name, distance
target and illustration live in `data/oaths.json` — see below.

The hero quote rotates by day of year through the `QUOTES` list in the same
script. The journal picks one of the twelve run / twelve ride / three walk
sentences in `js/app.js` from the activity id, so entries vary but stay stable
between refreshes.

## Changing the monthly oaths

`data/oaths.json` is the single place for a month's oath. One entry per month,
keyed `YYYY-MM`, with a `foot` and a `wheel` target:

```json
{
  "2026-12": {
    "foot": {
      "title": "The Road to the Golden Hall",
      "goal_km": 80,
      "image": "assets/oaths/2026-12-edoras.webp",
      "alt": "Short description of the illustration"
    },
    "wheel": {
      "title": "The Ride to the Black Gate",
      "goal_km": 220,
      "image": "assets/oaths/2026-12-black-gate.webp",
      "alt": "Short description of the illustration"
    }
  }
}
```

To change the month:

1. Save the two graphics somewhere convenient (e.g. Downloads), then convert
   them to WebP with the helper:

   ```powershell
   python scripts/make_oath_image.py "$env:USERPROFILE\Downloads\*.png" --prefix 2026-12
   ```

   It writes `assets/oaths/2026-12-<name>.webp`, scaled to 1600 px wide and
   named URL-safely. It accepts a folder or a wildcard, and converts every
   PNG/JPEG inside. (Needs `pip install pillow` once; it is only a helper —
   the site itself has no dependencies.) You can also drop prepared `.webp`
   files straight into `assets/oaths/` by hand.
2. Copy `<month>.json` out as a new block in `data/oaths.json`, update the key,
   and edit `title`, `goal_km`, `image` and `alt`.
3. Commit. The Strava workflow only rewrites `data/data.json`, so this file is
   never touched.

The names and targets also feed `data/data.json` (`goals.month`), so the card,
the progress bar and the ledger can never disagree. If a month has no entry —
or no `image` — the card falls back to its default title and target, and simply
shows no "View the illustration" button. The button only appears once that oath
is kept.

Aim for roughly **16:9**, about **1600 px wide** and under **~450 KB** per image
(WebP is ideal). Add any new files to the shell list in `sw.js` if they should
be available offline.

### Two deliberate choices

**Kilometres are the unit; leagues are decoration.** The previous version
labelled kilometres as "leagues" and mixed the two in the same page. Here a
league is only ever shown as an explicit conversion (1 league ≈ 4.828 km), and
never as a unit on a distance that is really kilometres.

**The marker follows the road.** `js/journey.js` holds the route as a polyline
of map coordinates with a distance against each point. The marker is
interpolated *by distance*, so the dot is at Rivendell exactly when the ledger
reads 700 km. A straight line between two corners would drift off the map's own
geography as soon as you passed Bree.

## Accessibility

Lighthouse scores 100 for accessibility and best practice. Worth preserving:

- The journey bar is a real `progressbar` with `aria-valuenow`/`aria-valuetext`.
- The chart has a text summary in its `aria-label` and a full data table behind
  "View as a table".
- Map waymarks are `<button>`s with descriptive labels, so they are reachable by
  keyboard; the tooltip is `aria-hidden` to avoid duplicate announcements.
- `prefers-reduced-motion` disables every transition and the count-up.
- A kept oath's illustration opens in a native `<dialog>`: Esc and backdrop
  clicks close it, focus returns to the button, and the page behind it stops
  scrolling.
- Text on parchment uses `#33271a` and `#6b4a2a` — both above 4.5:1.

## Licensing note on the map

`assets/map.jpg` and `assets/map.webp` are resized copies of a third-party
Middle-earth map scan (originally from the earlier site). It is **not** original
artwork and is almost certainly still under copyright. Fine for a private
ledger; if this repo is public, replace it with your own map or a stylised route
diagram. `js/journey.js` is the only file that needs the coordinates changed.
