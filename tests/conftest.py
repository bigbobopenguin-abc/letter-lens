import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture(autouse=True)
def temp_data(tmp_path, monkeypatch):
    """Every test gets its own empty database."""
    from letterlens import config
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
