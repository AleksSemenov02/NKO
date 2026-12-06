"""Общая настройка pytest без отдельного конфиг-файла: делает пакет `app` (папка src) импортируемым."""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
