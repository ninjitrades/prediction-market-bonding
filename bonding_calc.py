#!/usr/bin/env python3
"""Bonding math for near-certain prediction-market positions.

A "bond" here is a share priced close to $1 that is expected to resolve at $1.

    edge           = 1 - price                     (profit per share if it resolves YES)
    return         = edge / price                  (return on the cash spent)
    return per day = return / days_left

Prices can be given in cents (96) or dollars (0.96). Optional checks:
  - position cap:  one market may be at most 5% of the book
  - theme cap:     one theme may be at most 20% of the book
  - exit line:     exit if the price falls below 93 cents
  - exit depth:    the full position should be sellable within 2 cents of the best bid
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field

MARKET_CAP = 0.05
THEME_CAP = 0.20
EXIT_PRICE = 0.93
MAX_EXIT_SLIPPAGE = 0.02


def parse_price(text: str) -> float:
    """Accept '96', '96c', '$0.96' or '0.96' and return dollars in (0, 1)."""
    raw = text.strip().lower().replace("¢", "c").replace("$", "")
    cents = raw.endswith("c")
    if cents:
        raw = raw[:-1]
    try:
        value = float(raw)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a price: {text!r}") from None
    if cents or value > 1:
        value /= 100
    if not 0 < value < 1:
        raise argparse.ArgumentTypeError(f"price must be between 0 and 1 dollar (got {text!r})")
    return value


@dataclass
class BondingResult:
    price: float
    days_left: float
    edge: float
    total_return: float
    return_per_day: float
    flags: list[str] = field(default_factory=list)


def bonding(
    price: float,
    days_left: float,
    position_pct: float | None = None,
    theme_pct: float | None = None,
    exit_slippage_cents: float | None = None,
    market_cap: float = MARKET_CAP,
    theme_cap: float = THEME_CAP,
    exit_price: float = EXIT_PRICE,
    max_exit_slippage: float = MAX_EXIT_SLIPPAGE,
) -> BondingResult:
    if not math.isfinite(days_left) or days_left <= 0:
        raise ValueError("--days must be a positive number")

    edge = 1 - price
    total_return = edge / price
    result = BondingResult(price, days_left, edge, total_return, total_return / days_left)

    if position_pct is not None:
        if position_pct > market_cap + 1e-12:
            result.flags.append(
                f"OVER MARKET CAP: position {position_pct:.1%} > {market_cap:.0%} limit"
            )
        else:
            result.flags.append(f"market cap ok: position {position_pct:.1%} <= {market_cap:.0%}")

    if theme_pct is not None:
        if theme_pct > theme_cap + 1e-12:
            result.flags.append(f"OVER THEME CAP: theme {theme_pct:.1%} > {theme_cap:.0%} limit")
        else:
            result.flags.append(f"theme cap ok: theme {theme_pct:.1%} <= {theme_cap:.0%}")

    if price < exit_price - 1e-12:
        result.flags.append(f"EXIT: price {price * 100:.1f}c is below the {exit_price * 100:.0f}c exit line")

    if exit_slippage_cents is not None:
        slip = exit_slippage_cents / 100
        if slip > max_exit_slippage + 1e-12:
            result.flags.append(
                f"EXIT DEPTH FAIL: full size costs {exit_slippage_cents:g}c, over the "
                f"{max_exit_slippage * 100:g}c limit"
            )
        else:
            result.flags.append(
                f"exit depth ok: full size within {exit_slippage_cents:g}c "
                f"(limit {max_exit_slippage * 100:g}c)"
            )
    return result


def format_result(r: BondingResult) -> str:
    lines = [
        "Prediction-market bonding check",
        f"  Price:              {r.price * 100:.1f}c",
        f"  Days left:          {r.days_left:g}",
        f"  Edge (1 - price):   {r.edge * 100:.2f}c per share",
        f"  Return to resolve:  {r.total_return:.2%}",
        f"  Return per day:     {r.return_per_day:.3%}",
    ]
    if r.flags:
        lines.append("  Checks:")
        lines.extend(f"    - {f}" for f in r.flags)
    return "\n".join(lines)


def pct(text: str) -> float:
    """'6' or '6%' -> 0.06."""
    try:
        return float(text.strip().rstrip("%")) / 100
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a percentage: {text!r}") from None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Edge and return-per-day for near-certain prediction-market positions.")
    p.add_argument("--price", type=parse_price, required=True, help="share price, e.g. 96, 96c or 0.96")
    p.add_argument("--days", type=float, required=True, help="days until resolution")
    p.add_argument("--position-pct", type=pct, help="this market's share of the book, e.g. 4 (cap 5)")
    p.add_argument("--theme-pct", type=pct, help="this theme's share of the book, e.g. 18 (cap 20)")
    p.add_argument(
        "--exit-slippage-cents", type=float,
        help="cents below the best bid needed to sell the full position (limit 2)",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        r = bonding(
            args.price, args.days, args.position_pct, args.theme_pct, args.exit_slippage_cents
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(format_result(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
