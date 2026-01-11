import logging
import sys
from .settings import DEBUG, LOG_DIR

logger = logging.getLogger("hospital_fee")


def setup_logging(level: str = "INFO"):
    if DEBUG:
        log_level = logging.DEBUG
    else:
        log_level = getattr(logging, level.upper(), logging.INFO)

    logger.setLevel(log_level)
    logger.handlers.clear()

    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(log_level)

    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)

    logger.addHandler(console_handler)

    if DEBUG:
        file_handler = logging.FileHandler(str(LOG_DIR / "debug.log"))
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)


def get_logger(name: str = None) -> logging.Logger:
    if name:
        return logging.getLogger(f"hospital_fee.{name}")
    return logger
