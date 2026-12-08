
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_app_logger(log_file):
    log_file = Path(log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("voice_report_agent")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    # Avoid adding duplicate handlers when Streamlit reruns the app.
    if not logger.handlers:
        handler = RotatingFileHandler(
            log_file,
            maxBytes=2 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8"
        )

        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger
