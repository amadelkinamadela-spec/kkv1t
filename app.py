from contextlib import closing
from datetime import datetime, timedelta, timezone
from hmac import compare_digest
from ipaddress import ip_address
import logging
from os import environ
from pathlib import Path
import sqlite3
import sys

from flask import Flask, Response, abort, render_template, request
from waitress import serve


app = Flask(__name__)
ON_RAILWAY = bool(environ.get("RAILWAY_ENVIRONMENT_ID"))
DATA_DIR = Path(environ.get("RAILWAY_VOLUME_MOUNT_PATH") or Path(__file__).parent / "data")
DATABASE = DATA_DIR / "visits.sqlite3"
JOURNAL_PASSWORD = environ.get("JOURNAL_PASSWORD", "").encode()
DISPLAY_ZONE = timezone(timedelta(hours=5))
PAGE_SIZE = 100


def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DATABASE)) as db, db:
        db.execute("PRAGMA journal_mode = WAL")
        db.execute("""
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY,
                visited_at TEXT NOT NULL,
                ip TEXT NOT NULL
            )
        """)


def visitor_ip():
    address = request.headers.get("X-Real-IP") if ON_RAILWAY else request.remote_addr
    try:
        return str(ip_address(address))
    except ValueError:
        return None


@app.after_request
def set_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'"
    )
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.endpoint in {"home", "journal"}:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def home():
    if request.method == "GET":
        address = visitor_ip()
        if address:
            visited_at = datetime.now(timezone.utc)
            with closing(sqlite3.connect(DATABASE)) as db, db:
                db.execute(
                    "INSERT INTO visits (visited_at, ip) VALUES (?, ?)",
                    (visited_at.isoformat(timespec="seconds"), address),
                )
            app.logger.info("%s  IP %s", visited_at.astimezone(DISPLAY_ZONE).isoformat(timespec="seconds"), address)
    return render_template("index.html")


@app.get("/journal")
def journal():
    if not JOURNAL_PASSWORD:
        abort(404)

    auth = request.authorization
    if (
        auth is None
        or auth.type != "basic"
        or auth.username != "admin"
        or not compare_digest((auth.password or "").encode(), JOURNAL_PASSWORD)
    ):
        return Response(
            "Введите логин и пароль для просмотра журнала.\n",
            status=401,
            headers={"WWW-Authenticate": 'Basic realm="kkv1t journal", charset="UTF-8"'},
            mimetype="text/plain",
        )

    before = request.args.get("before", type=int)
    with closing(sqlite3.connect(DATABASE)) as db:
        if before is None:
            rows = db.execute(
                "SELECT id, visited_at, ip FROM visits ORDER BY id DESC LIMIT ?",
                (PAGE_SIZE + 1,),
            ).fetchall()
        else:
            if not 1 <= before <= 2**63 - 1:
                abort(400)
            rows = db.execute(
                "SELECT id, visited_at, ip FROM visits WHERE id < ? ORDER BY id DESC LIMIT ?",
                (before, PAGE_SIZE + 1),
            ).fetchall()

    entries = [
        (datetime.fromisoformat(visited_at).astimezone(DISPLAY_ZONE), ip)
        for _, visited_at, ip in rows[:PAGE_SIZE]
    ]
    return render_template(
        "journal.html",
        entries=entries,
        older=rows[PAGE_SIZE - 1][0] if len(rows) > PAGE_SIZE else None,
        paged=before is not None,
    )


@app.get("/health")
def health():
    return "OK"


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format="%(message)s")
    init_db()
    serve(app, host="0.0.0.0" if ON_RAILWAY else "127.0.0.1", port=int(environ.get("PORT", "8080")))
