
import os
import secrets
import subprocess
import sys
import threading

from pathlib import Path
from datetime import datetime, timezone

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    abort
)

from database.db import AutomationDB


PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOG_DIRECTORY = PROJECT_ROOT / "logs"
RUN_LOG = LOG_DIRECTORY / "dashboard-run.log"

app = Flask(__name__)

app.secret_key = (
    os.getenv("DASHBOARD_SECRET")
    or secrets.token_hex(32)
)

runner_lock = threading.Lock()
runner_process = None
runner_info = {}


def read_run_log(limit=80):
    """Read recent output from dashboard-launched jobs."""

    if not RUN_LOG.exists():
        return []

    lines = RUN_LOG.read_text(
        encoding="utf-8",
        errors="replace"
    ).splitlines()

    return lines[-limit:]


def get_runner_status():
    """Get the current dashboard-launched job status."""

    with runner_lock:

        if runner_process is None:
            state = "idle"
            return_code = None

        else:
            return_code = runner_process.poll()

            if return_code is None:
                state = "running"
            elif return_code == 0:
                state = "completed"
            else:
                state = "failed"

        return {
            **runner_info,
            "state": state,
            "return_code": return_code
        }


@app.route("/")
def index():

    database = AutomationDB()

    summary = database.get_summary()

    history = database.get_recent_history(
        limit=25
    )

    total = sum(summary.values())

    csrf_token = session.setdefault(
        "csrf_token",
        secrets.token_urlsafe(32)
    )

    return render_template(
        "index.html",
        summary=summary,
        history=history,
        total=total,
        runner=get_runner_status(),
        run_log=read_run_log(),
        csrf_token=csrf_token
    )


@app.route("/run", methods=["POST"])
def start_run():

    global runner_process, runner_info

    # Verify form token
    expected = session.get("csrf_token", "")
    submitted = request.form.get("csrf_token", "")

    if not expected or not submitted:
        abort(403)

    if not secrets.compare_digest(expected, submitted):
        abort(403)

    mode = request.form.get("mode")

    if mode not in ("one", "batch"):
        abort(400)

    command = [
        sys.executable,
        "-u",
        str(PROJECT_ROOT / "main.py")
    ]

    if mode == "one":

        command.append("--run-one")

    else:

        try:
            limit = int(request.form.get("limit", "5"))
        except ValueError:
            abort(400)

        if limit < 1 or limit > 1000:
            abort(400)

        command.extend([
            "--run-batch",
            "--limit",
            str(limit)
        ])

    LOG_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    with runner_lock:

        if (
            runner_process is not None
            and runner_process.poll() is None
        ):
            flash(
                "An automation job is already running.",
                "warning"
            )

            return redirect(url_for("index"))

        started_at = datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds")

        try:

            with RUN_LOG.open(
                "a",
                encoding="utf-8"
            ) as log_file:

                log_file.write(
                    f"\n--- New job: {started_at} ---\n"
                )

                log_file.flush()

                runner_process = subprocess.Popen(
                    command,
                    cwd=str(PROJECT_ROOT),
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    start_new_session=True
                )

            runner_info = {
                "mode": mode,
                "started_at": started_at,
                "process_id": runner_process.pid
            }

            flash(
                "Automation job started successfully.",
                "success"
            )

        except Exception as error:

            runner_process = None

            flash(
                f"Could not start automation: {error}",
                "error"
            )

    return redirect(url_for("index"))


@app.route("/health")
def health():

    return {
        "status": "ok",
        "application": "Automation Platform"
    }


@app.route("/favicon.ico")
def favicon():

    return "", 204


if __name__ == "__main__":

    print("\nAutomation Platform Dashboard")
    print("http://127.0.0.1:5000")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )
