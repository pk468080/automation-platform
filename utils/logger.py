
import logging
from pathlib import Path
from logging.handlers import RotatingFileHandler


def get_logger():

    project_root = Path(__file__).resolve().parents[1]

    log_directory = project_root / "logs"
    log_directory.mkdir(exist_ok=True)

    log_file = log_directory / "automation.log"

    logger = logging.getLogger("automation_platform")
    logger.setLevel(logging.INFO)

    if not logger.handlers:

        handler = RotatingFileHandler(
            log_file,
            maxBytes=2_000_000,
            backupCount=5,
            encoding="utf-8"
        )

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s"
        )

        handler.setFormatter(formatter)

        logger.addHandler(handler)

    return logger
