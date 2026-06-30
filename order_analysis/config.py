"""Конфигурация проекта"""

from pathlib import Path

BASE_DIR = Path("/content/order_analysis")
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"

OUTPUT_FILENAME = "summary_report.csv"
LOG_FILENAME = "errors.log"

STATUS_COLUMN = "status"
TARGET_STATUS = "Delivered"
AMOUNT_COLUMN = "total_amount"

REPORTS_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
