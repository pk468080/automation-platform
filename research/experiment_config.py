
from dataclasses import dataclass, asdict
from datetime import datetime
from urllib.parse import urlparse
import json
import uuid
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
EXPERIMENT_DIR = BASE_DIR / "experiments"

EXPERIMENT_DIR.mkdir(exist_ok=True)


@dataclass
class ExperimentConfig:

    project_name: str
    target_url: str
    keyword: str
    country: str
    device_type: str = "mixed"
    browser_mode: str = "visible"
    simulation_sessions: int = 2000
    session_duration: int = 180

    def validate(self):

        parsed = urlparse(self.target_url)

        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("Invalid website URL")

        if not self.keyword.strip():
            raise ValueError("Keyword is required")

        if not self.country.strip():
            raise ValueError("Country is required")

        if not self.project_name.strip():
            raise ValueError("Project name is required")

        if self.device_type not in (
            "desktop", "mobile", "tablet", "mixed"
        ):
            raise ValueError("Invalid device type")

        if self.browser_mode not in ("visible", "headless"):
            raise ValueError("Invalid browser mode")

        if not 1 <= self.simulation_sessions <= 5000:
            raise ValueError("Sessions must be between 1 and 5000")

        if not 1 <= self.session_duration <= 3600:
            raise ValueError("Invalid session duration")

    def save(self):

        self.validate()

        experiment_id = uuid.uuid4().hex[:12]

        data = asdict(self)

        data["experiment_id"] = experiment_id
        data["created_at"] = datetime.now().astimezone().isoformat()
        data["status"] = "Created"
        data["simulation_environment"] = "local_only"

        file_path = EXPERIMENT_DIR / f"{experiment_id}.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

        return file_path

