"""Tests for the NEXORA Python project.

These tests check the main Python logic without needing a browser:
health route, dashboard stats, Quick Scan category detection and the
keyword-based assistant. Run with: python -m pytest tests/test_nexora.py
If pytest is not installed, the same checks can be read as documentation
of how the Flask routes are expected to behave.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app, detect_category  # noqa: E402


def client():
    """Return a Flask test client for calling routes without a server."""
    app.config["TESTING"] = True
    return app.test_client()


def test_health_route_reports_ok():
    """The /health route should confirm that NEXORA is running."""
    response = client().get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["app"] == "NEXORA"


def test_stats_route_returns_dashboard_counts():
    """Dashboard counts should always contain the four main numbers."""
    response = client().get("/api/stats")
    assert response.status_code == 200
    data = response.get_json()
    for key in ("wardrobe_items", "upcoming_events", "open_tasks", "belongings"):
        assert key in data
        assert isinstance(data[key], int)
        assert data[key] >= 0


def test_detect_category_from_filename_keywords():
    """Quick Scan guesses category from filename words, not AI vision."""
    assert detect_category("blue_denim_jacket.jpg")[0] == "Outerwear"
    assert detect_category("white_shirt.png")[0] == "Tops"
    assert detect_category("black_jeans.jpg")[0] == "Bottoms"
    assert detect_category("running_shoes.jpg")[0] == "Shoes"
    assert detect_category("leather_handbag.jpg")[0] == "Bags"


def test_detect_category_unknown_filename_low_confidence():
    """Unknown filenames get a low-confidence default for user review."""
    category, confidence = detect_category("IMG_20261215.jpg")
    assert category == "Tops"
    assert confidence < 0.5


def test_assistant_is_keyword_based():
    """Assistant replies should route packing questions to Travel module."""
    response = client().post("/api/assistant", json={"message": "help me pack for a trip"})
    assert response.status_code == 200
    reply = response.get_json()["reply"].lower()
    assert "travel" in reply or "packing" in reply


def test_assistant_lost_item_uses_belongings_finder():
    """Lost-item questions should point to Belongings Finder Lost Mode."""
    response = client().post("/api/assistant", json={"message": "I lost my charger"})
    assert response.status_code == 200
    reply = response.get_json()["reply"].lower()
    assert "belongings" in reply or "lost mode" in reply


def test_home_page_loads():
    """The main page template should load through Flask."""
    response = client().get("/")
    assert response.status_code == 200
    assert b"NEXORA" in response.data
