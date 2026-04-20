#!/usr/bin/env python3
"""
Prepare reproducible SQLite database snapshots for performance benchmarking.

Creates snapshots for every combination of:
  - users:   1, 10, 100
  - tweets:  100, 1000, 10000
  - consent: none, statistics, statistics+advertisement

Each snapshot is stored under  benchmark/privacy_testsuite/db_snapshots/
with filename  db_u{U}_n{N}_c{CONSENT}.sqlite3

Run from the project root:
    python3 benchmark/privacy_testsuite/prepare_databases.py
"""

import itertools
import os
import shutil
import sqlite3
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path

from lorem_text import lorem

# ── paths ────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent  # miniTwitter_gdpr/
SNAPSHOT_DIR = Path(__file__).resolve().parent / "db_snapshots"
TEMPLATE_DB  = PROJECT_ROOT / "db.sqlite3"
MANAGE_PY    = PROJECT_ROOT / "manage.py"

# ── parameter space ─────────────────────────────────────────────────────
CONFIGS        = [(1, 100), (10, 1000), (100, 10000)]   # (users, tweets)
CONSENT_LEVELS = ["none", "statistics", "statistics_ads"]

PASSWORD_HASH = (
    "pbkdf2_sha256$12000$iV0sZ7R8KrVJ$"
    "xcIuLw2+ucijlFbCtpRFIy3DxlIANgGjZxJP1pa4kVo="
)


def _random_text():
    t = lorem.paragraph()
    if len(t) > 140:
        t = t[:137] + "..."
    return t


def _create_template_db():
    """Run migrate on a fresh DB to get the schema."""
    template = SNAPSHOT_DIR / "_template.sqlite3"
    if template.exists():
        return template

    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{template}"
    # We run migrate using the project's manage.py but point it at a fresh DB
    # by temporarily copying settings. Instead, we just copy the existing DB
    # and wipe its data.
    shutil.copy2(TEMPLATE_DB, template)
    db = sqlite3.connect(template)
    cur = db.cursor()
    # Get all table names
    tables = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE 'django_%' AND name != 'auth_permission' AND name != 'auth_group'").fetchall()]
    for t in tables:
        try:
            cur.execute(f"DELETE FROM {t}")
        except Exception:
            pass
    # Reset sequences
    cur.execute("DELETE FROM sqlite_sequence")
    db.commit()
    db.close()
    return template


def build_snapshot(u: int, n: int, consent: str, template_path: Path):
    """Build one database snapshot."""
    tag = f"u{u}_n{n}_c{consent}"
    dest = SNAPSHOT_DIR / f"db_{tag}.sqlite3"
    if dest.exists():
        print(f"  [skip] {dest.name} already exists")
        return

    shutil.copy2(template_path, dest)
    db = sqlite3.connect(dest)
    cur = db.cursor()

    # ── 1. Create users ──────────────────────────────────────────────
    user_rows = []
    for i in range(u):
        user_rows.append((
            f"user{i}",                  # username
            f"user{i}@example.com",      # email
            PASSWORD_HASH,               # password  (logs in with "password")
            0,                           # is_superuser
            0,                           # is_staff
            f"First{i}",                 # first_name
            f"Last{i}",                  # last_name
            1,                           # is_active
            "2023-01-01 00:00:00.000000" # date_joined
        ))
    cur.executemany(
        "INSERT INTO twitt_user "
        "(username, email, password, is_superuser, is_staff, "
        " first_name, last_name, is_active, date_joined) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        user_rows,
    )
    user_ids = [r[0] for r in cur.execute("SELECT id FROM twitt_user").fetchall()]
    assert len(user_ids) == u, f"Expected {u} users, got {len(user_ids)}"

    # ── 2. Create tweets ─────────────────────────────────────────────
    import random
    random.seed(42)  # reproducibility
    twit_rows = []
    now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
    for j in range(n):
        author_id = user_ids[j % u]
        twit_id = str(uuid.uuid4())
        twit_rows.append((
            twit_id,
            _random_text(),
            now_ts,
            now_ts,
            author_id,
            now_ts,
            now_ts,
            "[]",   # special_categories JSON
        ))
    cur.executemany(
        "INSERT INTO twitt_twit "
        "(id, content, posted_on, updated_on, author_id, created_at, lastmodified_at, special_categories) "
        "VALUES (?,?,?,?,?,?,?,?)",
        twit_rows,
    )
    assert cur.execute("SELECT count(*) FROM twitt_twit").fetchone()[0] == n

    # ── 3. Set consent records ───────────────────────────────────────
    if consent in ("statistics", "statistics_ads"):
        consent_rows = []
        for uid in user_ids:
            consent_rows.append((uid, "statistics", "", 1, now_ts))
        cur.executemany(
            "INSERT INTO twitt_consentrecord "
            "(user_id, purpose, special_category, is_active, created_at) "
            "VALUES (?,?,?,?,?)",
            consent_rows,
        )
    if consent == "statistics_ads":
        consent_rows = []
        for uid in user_ids:
            consent_rows.append((uid, "personalized_ad", "", 1, now_ts))
        cur.executemany(
            "INSERT INTO twitt_consentrecord "
            "(user_id, purpose, special_category, is_active, created_at) "
            "VALUES (?,?,?,?,?)",
            consent_rows,
        )

    db.commit()
    db.close()
    print(f"  [done] {dest.name}  ({u} users, {n} tweets, consent={consent})")


def main():
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    print("Creating template database …")
    template = _create_template_db()

    combos = [(u, n, c) for (u, n) in CONFIGS for c in CONSENT_LEVELS]
    print(f"Building {len(combos)} snapshots …")
    for u, n, consent in combos:
        build_snapshot(u, n, consent, template)

    print(f"\nAll snapshots ready in {SNAPSHOT_DIR}/")


if __name__ == "__main__":
    main()
