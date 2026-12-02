from __future__ import annotations

import sys
from pathlib import Path


C2_DIR = Path(__file__).resolve().parents[2] / "scripts" / "c2"
if str(C2_DIR) not in sys.path:
    sys.path.insert(0, str(C2_DIR))
