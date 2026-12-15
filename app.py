"""NEXORA v2 — Your Intelligent Life Management System (real, persistent build).

What changed vs v1 (starter prototype):
  * SQLite persistence (nexora.db, auto-created on start) — wardrobe, belongings,
    belonging logs, events and tasks all survive a restart.
  * Bulk Wardrobe Scan — upload many photos at once; each photo is auto-tagged
    (category from filename keywords + dominant colour from Pillow) and reviewed
    in one batch screen before a single "Save all" click.
  * Smart Belongings Finder — one-tap logging, "Where is my ___?" predictions
    from frequency + recency + time-of-day, Lost Mode, put-back reminders,
    and a last-seen timeline. No more "I forgot to update the app".
  * All v1 modules kept: dashboard, Style Studio, Events + Smart Event Builder,
    Travel & Packing, Shopping, Daily Planner, Home Manager, NEXORA Assistant.
"""
import math
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "nexora.db"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024  # 64 MB per bulk upload

# ---------------------------------------------------------------- DB ----
def get_db():
    """Return the SQLite connection for this request, creating it once."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    """Create all tables if they do not exist and seed starter data."""
    db = sqlite3.connect(DB_PATH)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS wardrobe_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, category TEXT NOT NULL, colour TEXT NOT NULL,
        description TEXT DEFAULT '', image_path TEXT DEFAULT '',
        created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS belongings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE, place TEXT NOT NULL, room TEXT NOT NULL,
        last_seen_at TEXT, context TEXT DEFAULT '', times_seen INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS belonging_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        belonging_id INTEGER NOT NULL REFERENCES belongings(id),
        place TEXT NOT NULL, room TEXT NOT NULL,
        logged_at TEXT NOT NULL, context TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, event_date TEXT DEFAULT '', details TEXT DEFAULT '',
        tag TEXT DEFAULT 'Personal', created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, priority TEXT DEFAULT 'Normal',
        done INTEGER DEFAULT 0, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS home_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kind TEXT NOT NULL, name TEXT NOT NULL, detail TEXT DEFAULT '',
        due_date TEXT DEFAULT '', done INTEGER DEFAULT 0, created_at TEXT NOT NULL);
    """)
    db.commit()
    seed(db)
    db.close()

SEED_WARDROBE = [
    ("White cotton shirt", "Tops", "White", "Everyday · Smart casual",
     "https://images.unsplash.com/photo-1598033129183-c4f50c736f10?w=900&q=85"),
    ("Classic black T-shirt", "Tops", "Black", "Casual · Essential",
     "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=900&q=85"),
    ("Blue denim jeans", "Bottoms", "Blue", "Everyday · Casual",
     "https://images.unsplash.com/photo-1542272604-787c3835535d?w=900&q=85"),
    ("Tailored neutral blazer", "Outerwear", "Neutral", "Smart · Occasion wear",
     "https://images.unsplash.com/photo-1591047139829-d91aecb6caea?w=900&q=85"),
    ("Leather everyday bag", "Bags", "Brown", "Daily essential · Classic",
     "https://images.unsplash.com/photo-1548036328-c9fa89d128fa?w=900&q=85"),
    ("Minimal wristwatch", "Accessories", "Brown", "Finishing touch · Timeless",
     "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=900&q=85"),
    ("Relaxed white tee", "Tops", "White", "Weekend · Easy layer",
     "https://images.unsplash.com/photo-1503341504253-dff4815485f1?w=900&q=85"),
    ("Smart casual trousers", "Bottoms", "Neutral", "Polished · Versatile",
     "https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?w=900&q=85"),
    ("Everyday sneakers", "Shoes", "White", "Comfort · Everyday",
     "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=900&q=85"),
    ("Classic sunglasses", "Accessories", "Black", "Outdoor · Accessory",
     "https://images.unsplash.com/photo-1511499767150-a48a237f0083?w=900&q=85"),
    ("Casual denim jacket", "Outerwear", "Blue", "Layering · Weekend",
     "https://images.unsplash.com/photo-1543076447-215ad9ba6923?w=900&q=85"),
    ("Neutral shoulder bag", "Bags", "Neutral", "Everyday · Minimal",
     "https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=900&q=85"),
]
SEED_BELONGINGS = [
    ("Black watch", "Bedroom · Top drawer · Watch organiser", "Bedroom"),
    ("Laptop charger", "Study room · Desk drawer", "Study room"),
    ("Travel documents", "Home office · Document folder", "Home office"),
    ("Everyday handbag", "Bedroom · Wardrobe shelf", "Bedroom"),
    ("Headphones", "Study room · Desk organiser", "Study room"),
    ("Spare keys", "Home office · Key hook", "Home office"),
]

def seed(db):
    now = datetime.now().isoformat(timespec="seconds")
    if db.execute("SELECT COUNT(*) FROM wardrobe_items").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO wardrobe_items (name, category, colour, description, image_path, created_at)"
            " VALUES (?,?,?,?,?,?)",
            [(n, c, col, d, img, now) for n, c, col, d, img in SEED_WARDROBE])
    if db.execute("SELECT COUNT(*) FROM belongings").fetchone()[0] == 0:
        for name, place, room in SEED_BELONGINGS:
            cur = db.execute(
                "INSERT INTO belongings (name, place, room, last_seen_at, context, times_seen)"
                " VALUES (?,?,?,?,?,?)", (name, place, room, now, "Seeded example", 1))
            db.execute(
                "INSERT INTO belonging_logs (belonging_id, place, room, logged_at, context)"
                " VALUES (?,?,?,?,?)", (cur.lastrowid, place, room, now, "Seeded example"))
    if db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 0:
        today = datetime.now().date()
        db.executemany(
            "INSERT INTO events (title, event_date, details, tag, created_at) VALUES (?,?,?,?,?)",
            [("Family celebration", (today + timedelta(days=7)).isoformat(),
              "7:00 PM", "Personal", now),
             ("Project milestone", (today + timedelta(days=3)).isoformat(),
              "Due date", "Study", now)])
    if db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO tasks (title, priority, done, created_at) VALUES (?,?,?,?)",
            [("Review project requirements", "High", 0, now),
             ("Complete Python practice", "Medium", 0, now),
             ("Organise wardrobe categories", "Normal", 0, now)])
    if db.execute("SELECT COUNT(*) FROM home_items").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO home_items (kind, name, detail, due_date, done, created_at) VALUES (?,?,?,?,?,?)",
            [("grocery", "Milk", "Low stock — buy 1 litre", "", 0, now),
             ("grocery", "Rice", "About 2 kg left", "", 0, now),
             ("maintenance", "AC service", "Annual service",
              (datetime.now().date() + timedelta(days=10)).isoformat(), 0, now),
             ("renewal", "Wi-Fi bill", "Monthly bill",
              (datetime.now().date() + timedelta(days=5)).isoformat(), 0, now)])
    db.commit()

def row_to_dict(row):
    return dict(row) if row is not None else None

def now_iso():
    return datetime.now().isoformat(timespec="seconds")

# ------------------------------------------------- auto-tagging ----
CATEGORY_KEYWORDS = [
    (("tshirt", "t-shirt", "tee", "shirt", "kurta", "kurti", "top", "blouse"), "Tops"),
    (("jeans", "denim", "trouser", "pants", "shorts", "skirt", "legging",
      "jogger", "trackpant", "cargo"), "Bottoms"),
    (("blazer", "jacket", "coat", "hoodie", "sweater", "sweatshirt"), "Outerwear"),
    (("dress", "gown", "saree", "lehenga", "salwar"), "Dresses"),
    (("shoe", "sneaker", "sandal", "boot", "heel", "loafer", "slipper"), "Shoes"),
    (("bag", "handbag", "purse", "backpack", "wallet"), "Bags"),
    (("watch", "sunglass", "belt", "jewellery", "jewelry", "necklace", "ring",
      "cap", "hat", "scarf", "dupatta", "stole"), "Accessories"),
]
# (label, R, G, B)
COLOUR_PALETTE = [
    ("White", 245, 245, 245), ("Black", 35, 35, 35), ("Blue", 70, 95, 165),
    ("Brown", 135, 88, 52), ("Neutral", 178, 168, 148), ("Green", 75, 125, 82),
    ("Red", 175, 62, 62), ("Grey", 140, 140, 140), ("Pink", 232, 160, 180),
    ("Yellow", 235, 200, 80), ("Orange", 225, 130, 55), ("Purple", 130, 95, 165),
]

def detect_category(filename):
    """Guess clothing category from keywords in the photo filename."""
    low = filename.lower()
    # Outerwear first: "denim jacket" is a jacket, not jeans/trousers.
    if any(k in low for k in ("blazer", "jacket", "coat", "hoodie", "sweater", "sweatshirt")):
        return "Outerwear", 0.85
    for keywords, category in CATEGORY_KEYWORDS:
        if any(k in low for k in keywords):
            return category, 0.85
    return "Tops", 0.40  # default guess, low confidence — user corrects in review

def detect_colour(image_path):
    """Dominant colour via Pillow: downscale, average pixels, nearest palette colour."""
    try:
        from PIL import Image
        with Image.open(image_path) as im:
            im = im.convert("RGB").resize((40, 40))
            pixels = list(im.getdata())
        n = len(pixels)
        r = sum(p[0] for p in pixels) // n
        g = sum(p[1] for p in pixels) // n
        b = sum(p[2] for p in pixels) // n
        best, best_dist = None, 1e9
        for label, pr, pg, pb in COLOUR_PALETTE:
            d = math.sqrt((r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2)
            if d < best_dist:
                best, best_dist = label, d
        # confidence: closer to a palette colour = more confident (max dist ~440)
        confidence = round(max(0.45, min(0.97, 1 - best_dist / 440)), 2)
        return best, confidence, (r, g, b)
    except Exception:
        return "Neutral", 0.40, None

def auto_tag(filename, saved_path):
    """Combine category and colour guesses for Quick Scan review."""
    category, cat_conf = detect_category(filename)
    colour, col_conf, _rgb = detect_colour(saved_path)
    confidence = round((cat_conf + col_conf) / 2, 2)
    base = Path(filename).stem.replace("_", " ").replace("-", " ").strip() or category
    name = f"{colour} {category.lower().rstrip('s')}" if cat_conf >= 0.85 else base.title()
    return {"name": name, "category": category, "colour": colour,
            "confidence": confidence}

# ------------------------------------------------------------- pages ----
@app.get("/")
def home():
    return render_template("index.html")

@app.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)

@app.get("/health")
def health():
    """Simple health check: confirms the Flask app and database are running."""
    try:
        get_db().execute("SELECT 1").fetchone()
        database = "ok"
    except Exception:
        database = "error"
    return jsonify({"status": "ok", "app": "NEXORA", "database": database})

@app.get("/api/stats")
def stats():
    db = get_db()
    return jsonify({
        "wardrobe_items": db.execute("SELECT COUNT(*) FROM wardrobe_items").fetchone()[0],
        "upcoming_events": db.execute(
            "SELECT COUNT(*) FROM events WHERE event_date >= date('now')").fetchone()[0],
        "open_tasks": db.execute("SELECT COUNT(*) FROM tasks WHERE done=0").fetchone()[0],
        "belongings": db.execute("SELECT COUNT(*) FROM belongings").fetchone()[0],
    })

# ---------------------------------------------------------- wardrobe ----
@app.get("/api/wardrobe")
def list_wardrobe():
    db = get_db()
    q = (request.args.get("q") or "").strip().lower()
    cat = request.args.get("category") or "all"
    col = request.args.get("colour") or "all"
    rows = db.execute(
        "SELECT * FROM wardrobe_items ORDER BY id DESC").fetchall()
    items = []
    for r in rows:
        d = row_to_dict(r)
        if q and q not in (d["name"] + " " + d["category"] + " " + d["colour"]).lower():
            continue
        if cat != "all" and d["category"] != cat:
            continue
        if col != "all" and d["colour"] != col:
            continue
        d["image_url"] = _wardrobe_image(d)
        items.append(d)
    return jsonify(items)

@app.post("/api/wardrobe")
def add_wardrobe_item():
    payload = request.get_json(silent=True) or request.form
    name = str(payload.get("name", "")).strip()
    if not name:
        return jsonify(error="Item name is required"), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO wardrobe_items (name, category, colour, description, image_path, created_at)"
        " VALUES (?,?,?,?,?,?)",
        (name, payload.get("category", "Tops"), payload.get("colour", "Not set"),
         payload.get("description", "Added manually"), payload.get("image_path", ""), now_iso()))
    db.commit()
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM wardrobe_items WHERE id=?", (cur.lastrowid,)).fetchone())), 201

@app.delete("/api/wardrobe/<int:item_id>")
def delete_wardrobe_item(item_id):
    db = get_db()
    cur = db.execute("DELETE FROM wardrobe_items WHERE id=?", (item_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Wardrobe item not found"), 404
    return jsonify(deleted=item_id)

@app.post("/api/wardrobe/bulk-upload")
def bulk_upload():
    """Accept many photos at once; auto-tag each; return a review batch (not saved yet)."""
    files = request.files.getlist("photos") or request.files.getlist("files")
    if not files:
        return jsonify(error="No photos received. Choose one or more images."), 400
    batch = []
    for f in files:
        if not f.filename:
            continue
        ext = Path(f.filename).suffix.lower()
        if ext not in ALLOWED_EXT:
            batch.append({"filename": f.filename, "error": f"Unsupported file type: {ext}"})
            continue
        saved_name = f"{uuid.uuid4().hex[:12]}_{secure_filename(f.filename)}"
        saved_path = UPLOAD_DIR / saved_name
        f.save(saved_path)
        tag = auto_tag(f.filename, saved_path)
        batch.append({
            "filename": f.filename, "image_path": saved_name,
            "image_url": f"/uploads/{saved_name}",
            "name": tag["name"], "category": tag["category"],
            "colour": tag["colour"], "confidence": tag["confidence"],
            "description": "Added by Quick Scan",
        })
    if not batch:
        return jsonify(error="No valid images in this upload."), 400
    return jsonify({"items": batch, "count": len(batch)})

@app.post("/api/wardrobe/bulk-save")
def bulk_save():
    """Save a reviewed batch in one click."""
    payload = request.get_json(silent=True) or {}
    items = payload.get("items") or []
    if not items:
        return jsonify(error="Nothing to save."), 400
    db = get_db()
    saved = 0
    for it in items:
        if not str(it.get("name", "")).strip() or not it.get("image_path"):
            continue
        db.execute(
            "INSERT INTO wardrobe_items (name, category, colour, description, image_path, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (it["name"].strip(), it.get("category", "Tops"), it.get("colour", "Neutral"),
             it.get("description", "Added by Quick Scan"),
             Path(str(it["image_path"])).name, now_iso()))
        saved += 1
    db.commit()
    return jsonify(saved=saved, total=len(items))

# -------------------------------------------------------- belongings ----
@app.get("/api/belongings")
def list_belongings():
    db = get_db()
    q = (request.args.get("q") or "").strip().lower()
    room = request.args.get("room") or "all"
    rows = db.execute("SELECT * FROM belongings ORDER BY last_seen_at DESC").fetchall()
    out = []
    for r in rows:
        d = row_to_dict(r)
        if q and q not in (d["name"] + " " + d["place"]).lower():
            continue
        if room != "all" and d["room"] != room:
            continue
        out.append(d)
    return jsonify(out)

@app.post("/api/belongings")
def add_belonging():
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    place = str(payload.get("place", "")).strip()
    if not name or not place:
        return jsonify(error="Both item name and place are required."), 400
    room = str(payload.get("room") or place.split("·")[0].split(",")[0]).strip()
    db = get_db()
    existing = db.execute("SELECT id FROM belongings WHERE LOWER(name)=?",
                          (name.lower(),)).fetchone()
    if existing:
        return jsonify(error="That item already exists — use Quick Log to update its place."), 409
    cur = db.execute(
        "INSERT INTO belongings (name, place, room, last_seen_at, context, times_seen)"
        " VALUES (?,?,?,?,?,1)",
        (name, place, room, now_iso(), payload.get("context", "Saved manually")))
    db.execute(
        "INSERT INTO belonging_logs (belonging_id, place, room, logged_at, context)"
        " VALUES (?,?,?,?,?)",
        (cur.lastrowid, place, room, now_iso(), payload.get("context", "Saved manually")))
    db.commit()
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM belongings WHERE id=?", (cur.lastrowid,)).fetchone())), 201

@app.post("/api/belongings/log")
def log_belonging():
    """One-tap 'Just put it down' log: pick item, tap a place chip, done — no typing."""
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    place = str(payload.get("place", "")).strip()
    if not name or not place:
        return jsonify(error="Item name and place are required."), 400
    room = str(payload.get("room") or place.split("·")[0].split(",")[0]).strip()
    context = str(payload.get("context", "Put down")).strip()
    db = get_db()
    row = db.execute("SELECT * FROM belongings WHERE LOWER(name)=?",
                     (name.lower(),)).fetchone()
    stamp = now_iso()
    if row is None:
        cur = db.execute(
            "INSERT INTO belongings (name, place, room, last_seen_at, context, times_seen)"
            " VALUES (?,?,?,?,?,1)", (name, place, room, stamp, context))
        bid = cur.lastrowid
    else:
        bid = row["id"]
        db.execute(
            "UPDATE belongings SET place=?, room=?, last_seen_at=?, context=?,"
            " times_seen=times_seen+1 WHERE id=?", (place, room, stamp, context, bid))
    db.execute(
        "INSERT INTO belonging_logs (belonging_id, place, room, logged_at, context)"
        " VALUES (?,?,?,?,?)", (bid, place, room, stamp, context))
    db.commit()
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM belongings WHERE id=?", (bid,)).fetchone()))

def _hour_bucket(dt):
    h = dt.hour
    if 5 <= h < 12:
        return "morning"
    if 12 <= h < 17:
        return "afternoon"
    if 17 <= h < 22:
        return "evening"
    return "night"

@app.get("/api/belongings/suggest")
def suggest_belonging():
    """'Where is my ___?' — top 3 likely places from frequency + recency + time-of-day."""
    name = (request.args.get("name") or "").strip()
    if not name:
        return jsonify(error="Add ?name=charger (for example)."), 400
    db = get_db()
    row = db.execute(
        "SELECT * FROM belongings WHERE LOWER(name) LIKE ? ORDER BY times_seen DESC LIMIT 1",
        ("%" + name.lower() + "%",)).fetchone()
    if row is None:
        return jsonify(item=name, found=False, suggestions=[], message=
            f"No record of '{name}' yet. Log it once with Quick Log and NEXORA will start "
            "learning where it usually lives.")
    logs = db.execute(
        "SELECT * FROM belonging_logs WHERE belonging_id=? ORDER BY logged_at DESC LIMIT 50",
        (row["id"],)).fetchall()
    now = datetime.now()
    bucket = _hour_bucket(now)
    scores = {}
    for log in logs:
        try:
            when = datetime.fromisoformat(log["logged_at"])
        except ValueError:
            when = now
        score = 10.0  # every past sighting counts
        age_days = (now - when).days
        if age_days == 0:
            score += 30
        elif age_days <= 2:
            score += 20
        elif age_days <= 7:
            score += 10
        if _hour_bucket(when) == bucket:
            score += 12  # you usually put it there at this time of day
        key = (log["place"], log["room"])
        scores[key] = scores.get(key, 0) + score
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    top = max((s for _, s in ranked), default=1)
    suggestions = [{
        "place": place, "room": room,
        "confidence": int(round(min(95, 45 + 50 * score / top))),
        "reason": ("Most often kept here" if i == 0 else "Also seen here often")
                  + (f" · last seen here recently" if score >= 40 else ""),
    } for i, ((place, room), score) in enumerate(ranked[:3])]
    return jsonify(item=row["name"], found=True, last_seen=row["last_seen_at"],
                   suggestions=suggestions)

@app.post("/api/belongings/lost")
def lost_mode():
    """Lost Mode: 3 quick answers -> ranked places to check + search checklist."""
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    when_last = str(payload.get("when_last_used", "")).strip()
    where_last = str(payload.get("where_last_used", "")).strip()
    activity = str(payload.get("activity", "")).strip().lower()
    if not name:
        return jsonify(error="Tell NEXORA what you lost."), 400
    db = get_db()
    row = db.execute(
        "SELECT * FROM belongings WHERE LOWER(name) LIKE ? ORDER BY times_seen DESC LIMIT 1",
        ("%" + name.lower() + "%",)).fetchone()
    places = []
    if where_last:
        places.append({"place": where_last, "confidence": 88,
                       "reason": f"You last remember using it {where_last or 'there'} — check there first."})
    if row is not None:
        # "Usual home" = the place it has been logged most often, not just the last place.
        freq = db.execute(
            "SELECT place, COUNT(*) c FROM belonging_logs WHERE belonging_id=? "
            "GROUP BY place ORDER BY c DESC LIMIT 1", (row["id"],)).fetchone()
        usual = freq["place"] if freq else row["place"]
        usual_n = freq["c"] if freq else row["times_seen"]
        places.append({"place": usual, "confidence": 78,
                       "reason": f"Its usual home is {usual} (logged there {usual_n} time(s))."})
        logs = db.execute(
            "SELECT place, COUNT(*) c FROM belonging_logs WHERE belonging_id=? "
            "GROUP BY place ORDER BY c DESC LIMIT 2", (row["id"],)).fetchall()
        for log in logs:
            if log["place"] not in [p["place"] for p in places]:
                places.append({"place": log["place"], "confidence": 62,
                               "reason": "It has been left here before."})
    activity_places = {
        "study": "Study room · Desk and drawers", "work": "Study room · Desk and drawers",
        "cook": "Kitchen · Counter and shelves", "eat": "Dining area · Table",
        "sleep": "Bedroom · Bedside table", "bath": "Bathroom · Shelf",
        "travel": "Near the door · Bag and coat pockets", "gym": "Gym bag · Side pockets",
        "watch": "Living room · Sofa cushions and coffee table",
    }
    for key, place in activity_places.items():
        if key in activity:
            if place not in [p["place"] for p in places]:
                places.append({"place": place, "confidence": 55,
                               "reason": f"Linked to what you were doing ({activity})."})
            break
    if not places:
        places.append({"place": "Your usual spots — bedroom, desk and bag",
                       "confidence": 50,
                       "reason": "No history for this item yet, so start with the most common spots."})
    places = sorted(places, key=lambda p: -p["confidence"])[:3]
    checklist = [
        f"Retrace your steps since {when_last or 'you last used it'} — go room by room, don't skip.",
        f"Check place 1: {places[0]['place']}. Look under, behind and inside nearby drawers.",
        "Check the spots things slide into: sofa cushions, under the bed, coat and bag pockets.",
        "Check where it was last charged / used, then the room you went to next.",
        "Ask anyone at home if they moved it, and check the 'usual home' spot once more.",
        "If still missing, log it as lost here and re-check the top 3 places in an hour — fresh eyes help.",
    ]
    return jsonify(item=name, places=places, checklist=checklist,
                   when_last_used=when_last or "not given")

@app.get("/api/belongings/timeline")
def belonging_timeline():
    db = get_db()
    try:
        limit = int(request.args.get("limit", 20))
    except (TypeError, ValueError):
        limit = 20
    limit = max(1, min(limit, 100))
    rows = db.execute(
        "SELECT l.logged_at, l.place, l.room, l.context, b.name "
        "FROM belonging_logs l JOIN belongings b ON b.id=l.belonging_id "
        "ORDER BY l.logged_at DESC LIMIT ?", (limit,)).fetchall()
    return jsonify([row_to_dict(r) for r in rows])

@app.get("/api/belongings/reminders")
def belonging_reminders():
    """Put-back reminders: items logged as 'taken out' / 'out' and not yet put back."""
    db = get_db()
    rows = db.execute(
        "SELECT * FROM belongings WHERE LOWER(context) LIKE '%out%' "
        "OR LOWER(context) LIKE '%borrowed%' OR LOWER(context) LIKE '%taken%' "
        "ORDER BY last_seen_at DESC").fetchall()
    return jsonify([{
        "name": r["name"], "place": r["place"], "room": r["room"],
        "last_seen_at": r["last_seen_at"], "context": r["context"],
        "reminder": f"{r['name']} is still out — last seen at {r['place']}. Put it back in its usual spot.",
    } for r in rows])

# ------------------------------------------------------------ events ----
@app.get("/api/events")
def list_events():
    db = get_db()
    return jsonify([row_to_dict(r) for r in db.execute(
        "SELECT * FROM events ORDER BY event_date").fetchall()])

@app.post("/api/events")
def add_event():
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    if not title:
        return jsonify(error="Event title is required."), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO events (title, event_date, details, tag, created_at) VALUES (?,?,?,?,?)",
        (title, payload.get("event_date", ""), payload.get("details", ""),
         payload.get("tag", "Personal"), now_iso()))
    db.commit()
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM events WHERE id=?", (cur.lastrowid,)).fetchone())), 201

# ------------------------------------------------------------- tasks ----
@app.get("/api/tasks")
def list_tasks():
    db = get_db()
    return jsonify([row_to_dict(r) for r in db.execute(
        "SELECT * FROM tasks ORDER BY done, id").fetchall()])

@app.post("/api/tasks")
def add_task():
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", "")).strip()
    if not title:
        return jsonify(error="Task title is required."), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO tasks (title, priority, done, created_at) VALUES (?,?,0,?)",
        (title, payload.get("priority", "Normal"), now_iso()))
    db.commit()
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM tasks WHERE id=?", (cur.lastrowid,)).fetchone())), 201

@app.post("/api/tasks/<int:task_id>/toggle")
def toggle_task(task_id):
    db = get_db()
    cur = db.execute("UPDATE tasks SET done = 1 - done WHERE id=?", (task_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Task not found"), 404
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()))

# ------------------------------------------------------ style studio ----
OUTFIT_IDEAS = {
    "Wedding / Celebration": {"title": "Polished celebration look",
        "pieces": ["A well-fitted shirt or elegant top", "Tailored trousers or a coordinated traditional outfit",
                   "Clean dress shoes or polished flats", "A watch and one understated accessory"],
        "tip": "Choose one main colour and keep the remaining pieces complementary. Carry a light layer if the event continues into the evening.",
        "img": "https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=1000&q=85"},
    "Office": {"title": "Smart everyday work look",
        "pieces": ["Crisp shirt or simple blouse", "Tailored trousers", "Loafers or clean formal shoes", "Watch and structured bag"],
        "tip": "Keep the palette calm and coordinated. Make sure the outfit is comfortable for a full day.",
        "img": "https://images.unsplash.com/photo-1487222477894-8943e31ef7b2?w=1000&q=85"},
    "Casual outing": {"title": "Relaxed casual look",
        "pieces": ["Plain T-shirt or casual shirt", "Straight-fit jeans or relaxed trousers", "Clean sneakers", "Crossbody bag or simple watch"],
        "tip": "Use one accent colour in your shoes or accessory so the outfit feels intentional without looking overdone.",
        "img": "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?w=1000&q=85"},
    "Formal meeting": {"title": "Clean formal look",
        "pieces": ["Solid-colour shirt", "Dark tailored trousers", "Blazer if appropriate", "Formal shoes and a simple watch"],
        "tip": "Keep patterns subtle and check that the layers sit comfortably when seated and moving.",
        "img": "https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=1000&q=85"},
    "Travel day": {"title": "Comfort-first travel look",
        "pieces": ["Breathable T-shirt or soft shirt", "Comfortable trousers", "Supportive sneakers", "Light jacket and hands-free bag"],
        "tip": "Choose easy layers and keep travel documents, phone and charger in an accessible pocket.",
        "img": "https://images.unsplash.com/photo-1525507119028-ed4c629a60a3?w=1000&q=85"},
    "Date night": {"title": "Relaxed date-night look",
        "pieces": ["Clean shirt or elegant top", "Well-fitted trousers or jeans",
                   "Polished shoes or heels", "One simple accessory, nothing loud"],
        "tip": "Comfort first: pick pieces you can sit, walk and eat in easily. One accent colour is enough.",
        "img": "https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?w=1000&q=85"},
    "Outdoor party": {"title": "Easy outdoor party look",
        "pieces": ["Breathable shirt or top", "Comfortable chinos, jeans or a relaxed outfit", "Walkable shoes", "Sunglasses and a light layer"],
        "tip": "Check the weather first. Choose shoes that work on grass or uneven ground, and bring a light layer for later.",
        "img": "https://images.unsplash.com/photo-1529139574466-a303027c1d8b?w=1000&q=85"},
}
# occasion -> slots in head-to-toe order: (slot label, accepted categories)
OUTFIT_SLOTS = {
    "Wedding / Celebration": [("Top", ["Tops", "Dresses"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"]), ("Accessory", ["Accessories", "Bags"])],
    "Office": [("Top", ["Tops"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"]), ("Bag", ["Bags", "Accessories"])],
    "Casual outing": [("Top", ["Tops"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"]), ("Accessory", ["Accessories", "Bags"])],
    "Formal meeting": [("Top", ["Tops"]), ("Outerwear", ["Outerwear"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"])],
    "Travel day": [("Top", ["Tops"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"]), ("Bag", ["Bags", "Accessories"])],
    "Outdoor party": [("Top", ["Tops"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"]), ("Accessory", ["Accessories", "Outerwear"])],
    "Date night": [("Top", ["Tops", "Dresses"]), ("Bottoms", ["Bottoms"]), ("Shoes", ["Shoes"]), ("Accessory", ["Accessories", "Bags"])],
}
COLOUR_MOODS = {
    "Neutral tones": {"Neutral", "White", "Black", "Grey"},
    "Dark tones": {"Black", "Blue", "Brown", "Grey"},
    "Bright accents": {"Red", "Green", "Blue"},
    "Any coordinated palette": set(),
}

def _wardrobe_image(d):
    return d["image_path"] if d["image_path"].startswith("http") \
        else ("/uploads/" + d["image_path"] if d["image_path"] else "")

@app.get("/api/style/outfit")
def style_outfit():
    """Build an outfit from the user's OWN saved wardrobe items in SQLite.
    Falls back to stock inspiration only when the wardrobe has no usable item."""
    occasion = request.args.get("occasion") or "Casual outing"
    style = request.args.get("style") or ""
    mood = request.args.get("colour") or "Any coordinated palette"
    setting = request.args.get("setting") or ""
    db = get_db()
    rows = [row_to_dict(r) for r in db.execute(
        "SELECT * FROM wardrobe_items ORDER BY id").fetchall()]
    used_ids, picks, missing = set(), [], []
    wanted = COLOUR_MOODS.get(mood, set())
    for slot, cats in OUTFIT_SLOTS.get(occasion, OUTFIT_SLOTS["Casual outing"]):
        pool = [d for d in rows if d["id"] not in used_ids and d["category"] in cats]
        pick = None
        if wanted:
            mood_pool = [d for d in pool if d["colour"] in wanted]
            pick = mood_pool[0] if mood_pool else None
        if pick is None and pool:
            pick = pool[0]
        if pick:
            used_ids.add(pick["id"])
            picks.append({"slot": slot, "id": pick["id"], "name": pick["name"],
                          "category": pick["category"], "colour": pick["colour"],
                          "description": pick.get("description", ""),
                          "image_url": _wardrobe_image(pick)})
        else:
            missing.append(slot)
    idea = OUTFIT_IDEAS.get(occasion, OUTFIT_IDEAS["Casual outing"])
    if not picks:
        return jsonify({"source": "inspiration", "occasion": occasion, "style": style,
                        "colour_mood": mood, "setting": setting, "title": idea["title"],
                        "pieces": idea["pieces"], "tip": idea["tip"], "img": idea["img"],
                        "items": [], "missing": [s for s, _ in OUTFIT_SLOTS.get(occasion, [])],
                        "note": "Your wardrobe is empty for this look, so this is stock inspiration. "
                                "Quick Scan your own clothes and Style Studio will build from them."})
    return jsonify({"source": "wardrobe", "occasion": occasion, "style": style,
                    "colour_mood": mood, "setting": setting, "title": idea["title"],
                    "tip": idea["tip"], "img": picks[0]["image_url"] or idea["img"],
                    "items": picks, "missing": missing,
                    "note": ("All items are from your saved wardrobe." if not missing else
                             f"From your wardrobe — missing {', '.join(missing)}: Quick Scan more clothes to complete the look.")})

# -------------------------------------------------------- home manager ----
@app.get("/api/home")
def list_home():
    db = get_db()
    kind = request.args.get("kind") or "all"
    q = "SELECT * FROM home_items" + (" WHERE kind=?" if kind != "all" else "") + " ORDER BY done, due_date, id"
    args = (kind,) if kind != "all" else ()
    return jsonify([row_to_dict(r) for r in db.execute(q, args).fetchall()])

@app.post("/api/home")
def add_home():
    payload = request.get_json(silent=True) or {}
    kind = str(payload.get("kind", "grocery")).strip().lower()
    name = str(payload.get("name", "")).strip()
    if kind not in ("grocery", "maintenance", "renewal"):
        return jsonify(error="kind must be grocery, maintenance or renewal"), 400
    if not name:
        return jsonify(error="Item name is required."), 400
    db = get_db()
    cur = db.execute(
        "INSERT INTO home_items (kind, name, detail, due_date, done, created_at) VALUES (?,?,?,?,0,?)",
        (kind, name, payload.get("detail", ""), payload.get("due_date", ""), now_iso()))
    db.commit()
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM home_items WHERE id=?", (cur.lastrowid,)).fetchone())), 201

@app.post("/api/home/<int:item_id>/toggle")
def toggle_home(item_id):
    db = get_db()
    cur = db.execute("UPDATE home_items SET done = 1 - done WHERE id=?", (item_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Home item not found"), 404
    return jsonify(row_to_dict(db.execute(
        "SELECT * FROM home_items WHERE id=?", (item_id,)).fetchone()))

@app.delete("/api/home/<int:item_id>")
def delete_home(item_id):
    db = get_db()
    cur = db.execute("DELETE FROM home_items WHERE id=?", (item_id,))
    db.commit()
    if cur.rowcount == 0:
        return jsonify(error="Home item not found"), 404
    return jsonify(deleted=item_id)

# ---------------------------------------------------------- assistant ----
@app.post("/api/assistant")
def assistant():
    """Keyword-based assistant: match words to a module and reply. Not AI."""
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip().lower()
    if not message:
        return jsonify(reply="Type a question and I will help you plan it.")
    if message in ("hi", "hello", "hey", "hii", "namaste") or message.startswith(("hi ", "hello ", "hey ")):
        reply = ("Hello! I can help with your wardrobe and Quick Scan, finding belongings, "
                 "events, travel packing, shopping and daily tasks. What would you like to do?")
    elif any(w in message for w in ["lost", "can't find", "cannot find", "missing"]):
        reply = ("Don't panic — open Belongings Finder and use Lost Mode. Tell it what you lost, "
                 "when you last used it and what you were doing, and it will rank the top 3 places "
                 "to check first, with a step-by-step search checklist.")
    elif any(w in message for w in ["outdoor party", "party", "birthday", "celebration", "picnic", "gathering"]):
        reply = (
            "Absolutely — I can help you organise the whole outdoor party, not just give you a short list.\n\n"
            "Open Events & Occasions and use the Smart Event Builder. Enter the date, start time, guest count, location, budget (optional), theme and food notes. NEXORA will build: (1) a preparation checklist with tick boxes, (2) a guest list and RSVP tracker, (3) a shopping starter list, and (4) a timeline for one week before, two days before and the event day.\n\n"
            "Remember to confirm venue permission, accessibility, shade, drinking water, food allergies, weather and an indoor backup. The plan is a starting point you can edit.")
    elif any(w in message for w in ["where", "kept", "stored", "find", "charger"]):
        reply = ("Open Belongings Finder and type the item name in 'Where is my ___?' — NEXORA "
                 "predicts its top 3 likely places from where you usually keep it, when you last "
                 "logged it and the time of day. One tap on a place chip logs it, so the prediction "
                 "gets smarter every time you put something down.")
    elif any(w in message for w in ["scan", "wardrobe", "upload", "photo", "closet"]):
        reply = ("Open My Wardrobe and use Quick Scan Wardrobe: select or photograph many items at "
                 "once (or one photo of a whole shelf). NEXORA auto-detects each item's category and "
                 "colour, you correct anything in the batch review, then 'Save all' adds them to your "
                 "wardrobe in one click — no more adding items one by one.")
    elif any(w in message for w in ["outfit", "wear", "wedding", "style"]):
        reply = ("Open Style Studio, choose an occasion, and tap Generate — it now builds the outfit "
                 "from your own saved wardrobe items in the database (top, bottoms, shoes, accessory), "
                 "and only shows stock inspiration if your wardrobe has nothing usable for that look.")
    elif any(w in message for w in ["shopping", "grocery", "groceries", "buy", "market"]):
        reply = ("Open the Shopping List to note what to buy, and Home Manager for grocery "
                 "stock, maintenance and renewals with due dates, so nothing runs out "
                 "without warning.")
    elif any(w in message for w in ["travel", "pack", "trip", "holiday"]):
        reply = "Open Travel & Packing, enter your trip details, and create a checklist for clothing, footwear, toiletries, chargers and travel documents."
    elif any(w in message for w in ["task", "deadline", "plan my day", "assignment", "schedule"]):
        reply = "Open Daily Planner to add tasks. Tasks are now saved in the database, so they survive a restart. Start with the closest deadline, estimate the time needed, and break larger work into smaller steps."
    elif any(w in message for w in ["event", "occasion", "plan"]):
        reply = "Open Events & Occasions to add an event. Events are now saved in the database. Start with its name, date, guest list, location, food and preparation checklist."
    else:
        reply = ("I can help with wardrobe ideas and Quick Scan uploads, finding belongings, events, "
                 "outdoor parties, travel packing, shopping and daily tasks. Try asking about one of those.")
    return jsonify(reply=reply)

# ---------------------------------------------------------------- run ----
init_db()

if __name__ == "__main__":
    import os
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=True)
