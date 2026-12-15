import numpy as np
import pandas as pd
import pytest

from src.preprocess import load_data, parse_manual_df, prepare, series_to_df


def test_load():
    s = load_data()
    assert len(s) == 96
    assert s.isna().sum() == 0
    assert s.index.freqstr == "MS"


def test_range_filter():
    y = prepare(load_data(), 2018, True)
    assert y.index[0].year == 2018
    assert len(y) == 72


def test_no_log():
    y = prepare(load_data(), 2016, False)
    assert y.min() > 10000


def test_parse_manual_valid():
    df = series_to_df(load_data())
    s = parse_manual_df(df)
    assert len(s) == 96
    assert s.index.freqstr == "MS"


def test_parse_manual_too_short():
    idx = pd.date_range("2022-01-01", periods=12, freq="MS")
    df = pd.DataFrame({"Tanggal": idx, "Nilai": np.arange(1, 13) * 1000})
    with pytest.raises(ValueError, match="Minimal 36 bulan"):
        parse_manual_df(df)
