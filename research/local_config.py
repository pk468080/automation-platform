"""Configuration for offline browser QA only; no network execution."""
from dataclasses import dataclass

@dataclass(frozen=True)
class LocalTestConfig:
    keyword: str
    sessions: int = 1
    concurrency: int = 1
    duration_seconds: int = 3
    browser_mode: str = "visible"

    def __post_init__(self):
        if not isinstance(self.keyword, str) or not self.keyword.strip():
            raise ValueError("A test keyword is required")
        if len(self.keyword) > 200:
            raise ValueError("Keyword must be at most 200 characters")
        for name, value, maximum in (
            ("sessions", self.sessions, 5000),
            ("concurrency", self.concurrency, 5),
            ("duration_seconds", self.duration_seconds, 3600),
        ):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError(f"{name} must be an integer between 1 and {maximum}")
        if self.concurrency > self.sessions:
            raise ValueError("Concurrency cannot exceed total sessions")
        if self.browser_mode not in ("visible", "headless"):
            raise ValueError("Invalid browser mode")

    @property
    def environment(self):
        return "offline_local"
