import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from verify_sources import check_shape


def test_facts_are_well_formed():
    assert check_shape(json.loads((ROOT / "facts.json").read_text(encoding="utf-8"))) == []
