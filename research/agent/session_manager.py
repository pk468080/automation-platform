
import os
import signal
import subprocess
import sys
import threading

from pathlib import Path
from datetime import datetime
from research.search_simulator import load_experiment


BASE_DIR = Path(__file__).resolve().parents[2]
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(exist_ok=True)


class SessionManager:

    def __init__(self):

        self.process = None
        self.experiment_id = None
        self.started_at = None
        self.log_path = LOG_DIR / "browser_agent.log"
        self.lock = threading.RLock()
        self.stopped = False

    def start(self, experiment_id):

        with self.lock:

            if self.is_running():
                return False, "A session is already running"

            config = load_experiment(experiment_id)

            if config.get("simulation_environment") != "local_only":
                return False, "Only local tests are supported"

            self.experiment_id = experiment_id
            self.started_at = datetime.now().astimezone().isoformat()
            self.stopped = False

            command = [
                sys.executable,
                "-u",
                "-m",
                "research.agent.browser_agent",
                "--experiment",
                experiment_id
            ]

            with open(self.log_path, "w", encoding="utf-8") as log:

                self.process = subprocess.Popen(
                    command,
                    cwd=str(BASE_DIR),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    start_new_session=True
                )

            return True, "Browser session started"

    def stop(self):

        with self.lock:

            if not self.is_running():
                return False, "No active session"

            try:

                os.killpg(
                    self.process.pid,
                    signal.SIGTERM
                )

                try:
                    self.process.wait(timeout=5)

                except subprocess.TimeoutExpired:

                    os.killpg(
                        self.process.pid,
                        signal.SIGKILL
                    )

                    self.process.wait()

            except ProcessLookupError:
                self.process.wait()

            self.stopped = True

            return True, "Session stopped"

    def is_running(self):

        return (
            self.process is not None
            and self.process.poll() is None
        )

    def status(self):

        with self.lock:

            if self.is_running():
                state = "Running"

            elif self.process is None:
                state = "Idle"

            elif self.stopped:
                state = "Stopped"

            elif self.process.returncode == 0:
                state = "Completed"

            else:
                state = "Failed"

            return {
                "status": state,
                "experiment_id": self.experiment_id,
                "started_at": self.started_at
            }

    def read_logs(self):

        if not self.log_path.exists():
            return "No browser activity yet."

        return self.log_path.read_text(
            encoding="utf-8",
            errors="replace"
        )[-12000:]


session_manager = SessionManager()
