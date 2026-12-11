import json
from pathlib import Path

LANG = json.loads((Path(__file__).parent / "lang.json").read_text(encoding="utf-8"))
