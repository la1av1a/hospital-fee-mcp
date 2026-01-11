import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = BASE_DIR / "logs"

DEBUG = os.getenv("HIRA_DEBUG", "false").lower() in ("true", "1", "yes")
INTEGRATION_TEST = os.getenv("HIRA_INTEGRATION", "false").lower() in ("true", "1", "yes")

LOG_DIR.mkdir(exist_ok=True)
