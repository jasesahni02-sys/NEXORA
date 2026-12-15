# NEXORA — Your Intelligent Life Management System

NEXORA is a Flask web app — a personal life OS that brings your wardrobe,
outfits, belongings, events, travel, shopping and daily tasks into one dashboard.

Everything you add is saved in a SQLite database (`nexora.db`, created
automatically on first run), so your data is still there after you restart
the app.

## Team

- **Jase Sahni** (2610994009)
- **Saksham Verma** (2610994019)

Problem Solving using Python Programming (26CSE1103)

## Features

- **Dashboard** — live counts of wardrobe items, belongings, open tasks and
  upcoming events, from `/api/stats`.
- **My Wardrobe + Quick Scan** — add clothes one at a time, or drop many
  photos at once. Quick Scan suggests a name, category and colour for each
  photo, shows a batch-review grid, and saves the whole batch in one click.
  One photo = one item.
- **Style Studio** — builds outfits for different occasions from your own
  saved wardrobe items, preferring your chosen colour mood.
- **Smart Belongings Finder** — one-tap "Just put it down" logging, a
  "Where is my ___?" predictor showing the top 3 likely places with a
  confidence %, Lost Mode with a search checklist, put-back reminders and a
  last-seen timeline.
- **Events + Smart Event Builder**, **Travel & Packing** (packing list depends
  on trip length and type), **Shopping List**, **Daily Planner** and
  **Home Manager** (grocery stock, maintenance and renewal lists).
- **NEXORA Assistant** — keyword-based help inside the app.

## How to run

1. Install Python 3.10 or newer.
2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:

   ```bash
   python app.py
   ```

4. Open the local address shown in the terminal in your browser.
5. Optional check: open `/health` on the same address. It should show
   `{"status": "ok", "app": "NEXORA"}`.

## Tech used

- Python + Flask (`app.py`)
- SQLite for persistence
- HTML, CSS and JavaScript (`templates/`, `static/`)
- Pillow for dominant-colour detection from photos

## Honest limits

- Auto-detection uses filename keywords + dominant colour, not full AI vision.
  The batch-review screen exists so you can correct any wrong tag.
- Smart Finder percentages depend on your logging history, so they change as
  you log more items.
- Photos are stored locally in `static/uploads/`; there is no cloud sync,
  login or multi-user support yet.
- Demo wardrobe images are stock photos until you replace them with your own.
- The Shopping List is session-only; the other modules are backed by SQLite.
- The assistant uses keyword routing, not ChatGPT.

## Project structure

```text
NEXORA/
  app.py                  Main Flask application and API routes
  nexora.html             Standalone HTML version, opens in a browser
  requirements.txt        Python libraries needed to run the app
  templates/index.html    Main page template shown by Flask
  static/style.css        Colours, spacing and layout
  static/app.js           Page actions without reloading
  static/uploads/         Your uploaded photos, kept out of GitHub
```

## Standalone HTML version

`nexora.html` is a single-file version of NEXORA. Open it directly in a
browser to see the interface without running Python. Its images are
optimised for the web so the file loads quickly.

## Future work

- Login and multi-user support, so each person has their own workspace.
- Cloud sync for wardrobe photos and belongings history.
- Better image detection, beyond filename keywords and dominant colour.
- Mobile-friendly reminders for events, packing and put-back items.

## Demo guide

1. Open the dashboard and check the live counts.
2. Add a wardrobe item with Quick Scan and review the suggested tag.
3. Log a belonging with "Just put it down", then ask where it is.
4. Build an outfit in Style Studio from saved wardrobe items.
5. Ask the assistant a keyword question, for example about packing.

## Development notes

- One file per commit, each message says what changed and why.
- `.gitignore` keeps database, uploads, secrets and auto-made files out.
- Assistant is keyword-based, detection is filename plus colour, not AI.
- Branch, pull request and merge show team workflow in GitHub history.
