import sys
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy.exc import OperationalError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import db  # noqa: E402
import load  # noqa: E402


def test_clean_turns_nan_and_nat_into_none():
    df = pd.DataFrame({"a": [1, None], "b": ["x", None], "t": [pd.Timestamp("2026-01-01"), pd.NaT]})
    rows = load._clean(df)
    assert rows[1] == (None, None, None)
    assert rows[0][1] == "x"


def test_retry_gives_up_after_three_attempts(monkeypatch):
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    calls = {"n": 0}

    @db.retry(attempts=3, wait_seconds=0)
    def always_fails():
        calls["n"] += 1
        raise OperationalError("select 1", {}, Exception("boom"))

    with pytest.raises(OperationalError):
        always_fails()
    assert calls["n"] == 3


def test_retry_recovers_when_connection_comes_back(monkeypatch):
    monkeypatch.setattr(db.time, "sleep", lambda s: None)
    calls = {"n": 0}

    @db.retry(attempts=3, wait_seconds=0)
    def flaky():
        calls["n"] += 1
        if calls["n"] < 2:
            raise OperationalError("select 1", {}, Exception("blip"))
        return "ok"

    assert flaky() == "ok"
