import argparse

import pytest

from bonding_calc import bonding, main, parse_price


@pytest.mark.parametrize("text,expected", [("96", 0.96), ("96c", 0.96), ("0.96", 0.96), ("$0.96", 0.96), ("93.5", 0.935)])
def test_parse_price(text, expected):
    assert parse_price(text) == pytest.approx(expected)


@pytest.mark.parametrize("text", ["0", "100", "150", "-5", "abc"])
def test_parse_price_rejects(text):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_price(text)


def test_math():
    r = bonding(0.96, 10)
    assert r.edge == pytest.approx(0.04)
    assert r.total_return == pytest.approx(0.04 / 0.96)
    assert r.return_per_day == pytest.approx(0.04 / 0.96 / 10)


def test_days_must_be_positive():
    with pytest.raises(ValueError):
        bonding(0.96, 0)


def test_caps():
    r = bonding(0.96, 10, position_pct=0.06, theme_pct=0.18)
    assert any(f.startswith("OVER MARKET CAP") for f in r.flags)
    assert any(f.startswith("theme cap ok") for f in r.flags)


def test_caps_at_limit_ok():
    r = bonding(0.96, 10, position_pct=0.05, theme_pct=0.20)
    assert not any("OVER" in f for f in r.flags)


def test_exit_line():
    assert any(f.startswith("EXIT:") for f in bonding(0.92, 5).flags)
    assert not any(f.startswith("EXIT:") for f in bonding(0.93, 5).flags)


def test_exit_depth():
    assert any("EXIT DEPTH FAIL" in f for f in bonding(0.96, 5, exit_slippage_cents=2.5).flags)
    assert any("exit depth ok" in f for f in bonding(0.96, 5, exit_slippage_cents=1.5).flags)


def test_cli(capsys):
    assert main(["--price", "96c", "--days", "20", "--position-pct", "4"]) == 0
    out = capsys.readouterr().out
    assert "Edge (1 - price):   4.00c" in out
    assert "market cap ok" in out


def test_cli_bad_days(capsys):
    assert main(["--price", "96", "--days", "-1"]) == 2
    assert "--days" in capsys.readouterr().err
