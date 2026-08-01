import sqlite3
import pandas as pd
import pytest
from market_risk_engine.database import read_frame, write_frame


def test_database_roundtrip():
    con = sqlite3.connect(":memory:")
    expected = pd.DataFrame({"instrument":["A","B"],"price":[1.0,2.0]})
    write_frame(con, "market_prices", expected)
    pd.testing.assert_frame_equal(read_frame(con, "market_prices"), expected)


def test_database_rejects_unknown_table():
    with pytest.raises(ValueError):
        write_frame(sqlite3.connect(":memory:"), "unsafe", pd.DataFrame())
