#!/usr/bin/env python3
"""
Prepare reproducible database + enforcer-state snapshots for benchmarking.

For the **enforced** app every tweet and consent record must be created
through the Django views so that the enforcement monitor (enfflash)
records the corresponding events.  Snapshots therefore include both the
SQLite database *and* the ``enfflash.state`` file.

Steps per (u, n, consent) combination
--------------------------------------
1. Start from a clean migrated DB with *u* users (inserted via SQL).
2. Boot the enforced Django app (``manage.py runserver --noreload``).
3. For each user, log in and POST *n/u* tweets through ``/post/twit/``.
4. Give consent through ``/gdpr/consent/`` as required by the consent
   level.
5. Gracefully stop the server (SIGINT so the monitor flushes state).
6. Copy ``db.sqlite3`` and ``enfflash.state`` into ``db_snapshots/``.

For **split** policies several enforcers run in parallel (one per
``*.mfotl``/``*.sig`` pair in the split directory), each maintaining its own
``enfflash.state_<name>`` file.  In that case the snapshot stores *all*
per-enforcer state files in a ``state_<tag>_split/`` directory.

Run from anywhere:
    python3 benchmark/privacy_testsuite/prepare_databases.py            # single policy
    python3 benchmark/privacy_testsuite/prepare_databases.py --policy split
    python3 benchmark/privacy_testsuite/prepare_databases.py --policy split:policies/split
"""

import argparse
import os
import json
import shutil
import signal
import sqlite3
import sys
import time
from pathlib import Path
from subprocess import Popen, PIPE, STDOUT
import uuid

import requests
from lorem_text import lorem
from tqdm import tqdm

# ── paths ────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent  # miniTwitter_gdpr/
SNAPSHOT_DIR = Path(__file__).resolve().parent / "db_snapshots"
TEMPLATE_DB  = SNAPSHOT_DIR / "_template.sqlite3"
MANAGE_PY    = PROJECT_ROOT / "manage.py"
LIVE_DB      = PROJECT_ROOT / "db.sqlite3"
STATE_FILE   = PROJECT_ROOT / "enfflash.state"

ENFGUARD_EXE = str(PROJECT_ROOT / "enfguard")

# ── parameter space ─────────────────────────────────────────────────────
CONFIGS        = [(10, 1000)]#, (100, 10000)]   # (users, tweets)
CONSENT_LEVELS = ["none"]#, "statistics", "statistics_ads"]

# ── URLs ─────────────────────────────────────────────────────────────────
BASE           = "http://127.0.0.1:8000"
LOGIN_URL      = f"{BASE}/accounts/login/"
POST_TWEET_URL = f"{BASE}/post/twit/"
CONSENT_URL    = f"{BASE}/gdpr/consent/"

PASSWORD_HASH = (
    "pbkdf2_sha256$12000$iV0sZ7R8KrVJ$"
    "xcIuLw2+ucijlFbCtpRFIy3DxlIANgGjZxJP1pa4kVo="
)

ADS_PER_USER = 2


def _split_dir(policy):
    """Return the split-policy directory for a split policy spec, else None.

    Mirrors drivers.minitwitter._split_dir so prepare and run agree:
      "split"        → "policies/split"   (default split directory)
      "split:<dir>"  → "<dir>"            (explicit override)
    """
    if policy == "split":
        return "policies/split"
    if policy and policy.startswith("split:"):
        return policy.split(":", 1)[1]
    return None


def _clear_state_files():
    """Remove the single and any per-enforcer state files from PROJECT_ROOT."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()
    for stale in PROJECT_ROOT.glob("enfflash.state_*"):
        stale.unlink()


def _random_text():
    t = lorem.paragraph()
    if len(t) > 140:
        t = t[:137] + "..."
    return t


# ─────────────────────────────────────────────────────────────────────────
#  Template: a migrated DB with empty application tables
# ─────────────────────────────────────────────────────────────────────────

def _create_template_db():
    """Copy the existing DB and wipe all application data."""
    if TEMPLATE_DB.exists():
        print(f"  Template already exists: {TEMPLATE_DB.name}")
        return
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(LIVE_DB, TEMPLATE_DB)
    db = sqlite3.connect(TEMPLATE_DB)
    cur = db.cursor()
    tables = [r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' "
        "AND name NOT LIKE 'django_%' "
        "AND name != 'auth_permission' "
        "AND name != 'auth_group'"
    ).fetchall()]
    for t in tables:
        try:
            cur.execute(f"DELETE FROM {t}")
        except Exception:
            pass
    try:
        cur.execute("DELETE FROM sqlite_sequence")
    except Exception:
        pass
    db.commit()
    db.close()
    print(f"  Template created: {TEMPLATE_DB.name}")


# ─────────────────────────────────────────────────────────────────────────
#  Server lifecycle helpers
# ─────────────────────────────────────────────────────────────────────────

def _kill_port():
    from subprocess import run
    run(["fuser", "-k", "8000/tcp"], stdout=PIPE, stderr=PIPE)
    time.sleep(0.5)


def _start_server(policy="minitwit_gdpr", split_dir=None):
    """Start the enforced Django dev server, return (proc, log_fh)."""
    _kill_port()

    # Remove old state so the monitor(s) start fresh for this snapshot
    _clear_state_files()

    env = os.environ.copy()
    env["INSTRLIB_EXE"] = ENFGUARD_EXE
    if split_dir is not None:
        # Parallel enforcement: one enforcer per *.mfotl/*.sig pair in split_dir.
        env["INSTRLIB_SPLIT"] = "1"
        env["INSTRLIB_SPLIT_DIR"] = split_dir
    else:
        env["INSTRLIB_FORMULA"] = f"policies/{policy}.mfotl"
        env["INSTRLIB_SIG"] = f"policies/{policy}.sig"

    log_fh = open(SNAPSHOT_DIR / "_server.log", "w")
    proc = Popen(
        [str(PROJECT_ROOT / ".venv" / "bin" / "python"), str(MANAGE_PY), "runserver", "--noreload"],
        stdin=PIPE, stdout=log_fh, stderr=STDOUT, text=True,
        cwd=str(PROJECT_ROOT), env=env,
    )
    # Wait until the server is ready
    for _ in range(30):
        time.sleep(1)
        try:
            r = requests.get(LOGIN_URL, timeout=2)
            if r.status_code == 200:
                return proc, log_fh
        except requests.ConnectionError:
            pass
    raise RuntimeError("Django server did not start within 30 s")


def _stop_server(proc, log_fh):
    """Stop the server so that enfflash saves its state file.

    We find the enfflash child process, send it SIGTERM so it saves its
    state file, poll until it exits, and only then terminate Django.
    """
    import psutil
    try:
        parent = psutil.Process(proc.pid)
        children = parent.children(recursive=True)
        enfguard_procs = [c for c in children
                          if any(x in c.name() for x in ("enfguard", "enfflash"))
                          or any(x in " ".join(c.cmdline()) for x in ("enfguard", "enfflash"))]
        for ep in enfguard_procs:
            os.kill(ep.pid, signal.SIGINT)   # SIGINT triggers state save
        # Poll until enfflash exits (can't waitpid on grandchild)
        for _ in range(30):
            time.sleep(0.5)
            if all(not ep.is_running() for ep in enfguard_procs):
                break
    except (psutil.NoSuchProcess, psutil.AccessDenied, ProcessLookupError):
        pass

    # Now kill Django
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
        proc.wait()
    time.sleep(1)
    log_fh.close()
    _kill_port()


# ─────────────────────────────────────────────────────────────────────────
#  HTTP helpers
# ─────────────────────────────────────────────────────────────────────────

def _login(username):
    s = requests.Session()
    s.get(LOGIN_URL)
    csrf = s.cookies["csrftoken"]
    r = s.post(LOGIN_URL, data={
        "username": username,
        "password": "password",
        "csrfmiddlewaretoken": csrf,
    })
    assert r.ok, f"Login failed for {username}: {r.status_code}"
    return s


def _post_tweet(session, text):
    csrf = session.cookies["csrftoken"]
    r = session.post(POST_TWEET_URL, data={
        "content": text,
        "twit_uid": str(uuid.uuid4()),
        "csrfmiddlewaretoken": csrf,
    }, allow_redirects=False)
    assert r.status_code == 302, f"post_tweet failed: {r.status_code}"


def _give_consent(session, purpose):
    csrf = session.cookies["csrftoken"]
    r = session.post(CONSENT_URL, data={
        "give_consent": purpose,
        "csrfmiddlewaretoken": csrf,
    }, allow_redirects=False)
    assert r.status_code == 302, f"give_consent({purpose}) failed: {r.status_code}"


# ─────────────────────────────────────────────────────────────────────────
#  Seed users via SQL (before starting the server)
# ─────────────────────────────────────────────────────────────────────────

def _seed_users(db_path, u):
    db = sqlite3.connect(db_path)
    cur = db.cursor()
    for i in range(u):
        cur.execute(
            "INSERT INTO twitt_user "
            "(username, email, password, is_superuser, is_staff, "
            " first_name, last_name, is_active, date_joined) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (f"user{i}", f"user{i}@example.com", PASSWORD_HASH,
             0, 0, f"First{i}", f"Last{i}", 1,
             "2023-01-01 00:00:00.000000"),
        )
    db.commit()
    db.close()


def _seed_ads(db_path, u, ads_per_user=ADS_PER_USER):
    """Seed simple active ads for recommendation and impression flows."""
    db = sqlite3.connect(db_path)
    cur = db.cursor()

    ad_count = max(1, u * ads_per_user)
    for i in range(ad_count):
        created_by_id = (i % u) + 1
        title = f"Sponsored post #{i + 1}"
        body = lorem.sentence()
        url = f"https://example.com/ad/{i + 1}"
        embedding = json.dumps([])
        cur.execute(
            "INSERT INTO twitt_ad "
            "(title, body, url, embedding, is_active, created_by_id, created_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                title,
                body,
                url,
                embedding,
                1,
                created_by_id,
                "2023-01-01 00:00:00.000000",
            ),
        )

    db.commit()
    db.close()


# ─────────────────────────────────────────────────────────────────────────
#  Build one snapshot
# ─────────────────────────────────────────────────────────────────────────

def build_snapshot(u, n, consent, policy="minitwit_gdpr", split_dir=None):
    tag = f"u{u}_n{n}_c{consent}"
    db_dest    = SNAPSHOT_DIR / f"db_{tag}.sqlite3"
    # Split runs keep one state file per enforcer; store them all in a
    # per-tag directory. Single runs keep the historical single .bin file.
    state_dest = (SNAPSHOT_DIR / f"state_{tag}_split") if split_dir is not None \
        else (SNAPSHOT_DIR / f"state_{tag}.bin")

    def _state_ready():
        if split_dir is not None:
            return state_dest.is_dir() and any(state_dest.iterdir())
        return state_dest.exists()

    if db_dest.exists() and _state_ready():
        print(f"  [skip] {tag} already exists")
        return

    print(f"  [{tag}] Preparing ({u} users, {n} tweets, consent={consent}) …")

    # 1. Fresh DB with users
    shutil.copy2(TEMPLATE_DB, LIVE_DB)
    _seed_users(LIVE_DB, u)
    _seed_ads(LIVE_DB, u)

    # 2. Start enforced server
    proc, log_fh = _start_server(policy, split_dir=split_dir)

    try:
        tweets_per_user = n // u
        extra = n % u

        # 4. Give consent
        if consent in ("statistics", "statistics_ads"):
            for i in tqdm(range(u)):
                session = _login(f"user{i}")
                _give_consent(session, "statistics")
            print(f"    Consent 'statistics' given for {u} users")

        if consent == "statistics_ads":
            for i in tqdm(range(u)):
                session = _login(f"user{i}")
                _give_consent(session, "personalized_ad")
            print(f"    Consent 'personalized_ad' given for {u} users")


        # 3. Log in as each user, post tweets
        for i in tqdm(range(u)):
            count = tweets_per_user + (1 if i < extra else 0)
            session = _login(f"user{i}")
            for j in tqdm(range(count)):
                _post_tweet(session, _random_text())
            if (i + 1) % max(1, u // 10) == 0 or i == u - 1:
                print(f"    user{i}: {count} tweets posted")

    finally:
        # 5. Graceful shutdown → monitor flushes enfflash.state
        _stop_server(proc, log_fh)

    # 6. Save snapshot pair
    assert LIVE_DB.exists(), "DB not found after server stop"
    shutil.copy2(LIVE_DB, db_dest)

    if split_dir is not None:
        state_files = sorted(PROJECT_ROOT.glob("enfflash.state_*"))
        assert state_files, (
            "no per-enforcer state files (enfflash.state_*) found after server "
            "stop — did the split enforcers start and flush state on SIGINT?"
        )
        if state_dest.exists():
            shutil.rmtree(state_dest)
        state_dest.mkdir(parents=True)
        for sf in state_files:
            shutil.copy2(sf, state_dest / sf.name)
        print(f"  [{tag}] Done ✓  ({len(state_files)} enforcer state files)")
    else:
        assert STATE_FILE.exists(), "enfflash.state not found after server stop"
        shutil.copy2(STATE_FILE, state_dest)
        print(f"  [{tag}] Done ✓")


# ─────────────────────────────────────────────────────────────────────────
#  Main
# ─────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--policy", default="minitwit_gdpr",
        help="Policy used to generate enforcer state. Use 'split' (or "
             "'split:<dir>') to prepare snapshots for parallel enforcement.",
    )
    parser.add_argument(
        "--exe", default=None,
        help="Path to the enfguard binary (overrides the built-in default).",
    )
    args = parser.parse_args()
    if args.exe:
        global ENFGUARD_EXE
        ENFGUARD_EXE = args.exe

    split_dir = _split_dir(args.policy)
    # Single-enforcer snapshots have always been generated with the full
    # minitwit_gdpr policy (the run-time policy only changes the formula/sig
    # passed to the monitor, not the recorded events). Keep that behaviour;
    # only a split spec changes how state is produced and stored.
    policy = "minitwit_gdpr"

    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    print("Creating template database …")
    _create_template_db()

    combos = [(u, n, c) for (u, n) in CONFIGS for c in CONSENT_LEVELS]
    mode = f"split ({split_dir})" if split_dir is not None else f"single ({policy})"
    print(f"\nBuilding {len(combos)} snapshots [{mode}] (this will take a while) …\n")
    for u, n, consent in combos:
        build_snapshot(u, n, consent, policy=policy, split_dir=split_dir)

    print(f"\nAll snapshots ready in {SNAPSHOT_DIR}/")


if __name__ == "__main__":
    main()
