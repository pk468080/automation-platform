
import json
import uuid

from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parents[2]
SESSION_DIR = BASE_DIR / "reports" / "sessions"

SESSION_DIR.mkdir(parents=True, exist_ok=True)


def create_session(experiment_id):

    session_id = uuid.uuid4().hex[:12]

    directory = SESSION_DIR / session_id
    directory.mkdir(exist_ok=False)

    session = {
        "session_id": session_id,
        "experiment_id": experiment_id,
        "environment": "offline_local",
        "created_at": datetime.now().astimezone().isoformat(),
        "status": "Created"
    }

    save_session(session)

    return session, directory


def save_session(session):

    session_id = session["session_id"]

    path = SESSION_DIR / session_id / "report.json"

    path.write_text(
        json.dumps(session, indent=4),
        encoding="utf-8"
    )

    return path


def list_sessions():

    sessions = []

    for path in SESSION_DIR.glob("*/report.json"):

        try:

            session = json.loads(
                path.read_text(encoding="utf-8")
            )

            sessions.append(session)

        except (OSError, ValueError):

            continue

    return sorted(
        sessions,
        key=lambda item: item.get("created_at", ""),
        reverse=True
    )

