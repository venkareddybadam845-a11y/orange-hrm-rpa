"""Logging: one rotating file for everything + per-run in-memory log feed shown on the dashboard."""
import logging
from logging.handlers import RotatingFileHandler

import config

_FMT = "%(asctime)s | %(levelname)-7s | %(message)s"


def get_logger() -> logging.Logger:
    logger = logging.getLogger("rpa")
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fh = RotatingFileHandler(config.LOG_DIR / "automation.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    fh.setFormatter(logging.Formatter(_FMT))
    sh = logging.StreamHandler()
    sh.setFormatter(logging.Formatter(_FMT))
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger
