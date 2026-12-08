# prediction-market-bonding

Edge and return-per-day math for "bonding" positions on prediction markets: shares priced close to $1 that are expected to resolve at $1.

```
edge           = 1 - price
return         = edge / price
return per day = return / days_left
```

Optional checks apply the limits the team uses for this style of trade:

- **Market cap:** one market may be at most 5% of the book.
- **Theme cap:** one theme (related markets) may be at most 20% of the book.
- **Exit line:** exit if the price falls below 93 cents.
- **Exit depth:** the full position should be sellable within 2 cents of the best bid.

Research only. The tool does the arithmetic and flags limits; it doesn't fetch prices, place orders, or make any claim about results.

## Install

No dependencies beyond Python 3.9+.

```bash
git clone https://github.com/ninjitrades/prediction-market-bonding.git
cd prediction-market-bonding
```

## Usage

Prices can be in cents (`96`, `96c`) or dollars (`0.96`):

```bash
python3 bonding_calc.py --price 96c --days 20 --position-pct 4 --theme-pct 18
```

```
Prediction-market bonding check
  Price:              96.0c
  Days left:          20
  Edge (1 - price):   4.00c per share
  Return to resolve:  4.17%
  Return per day:     0.208%
  Checks:
    - market cap ok: position 4.0% <= 5%
    - theme cap ok: theme 18.0% <= 20%
```

When limits are breached, each one is flagged:

```bash
python3 bonding_calc.py --price 0.91 --days 5 --position-pct 7 --exit-slippage-cents 3
```

```
Prediction-market bonding check
  Price:              91.0c
  Days left:          5
  Edge (1 - price):   9.00c per share
  Return to resolve:  9.89%
  Return per day:     1.978%
  Checks:
    - OVER MARKET CAP: position 7.0% > 5% limit
    - EXIT: price 91.0c is below the 93c exit line
    - EXIT DEPTH FAIL: full size costs 3c, over the 2c limit
```

## Use it from Python

```python
from bonding_calc import bonding

r = bonding(price=0.96, days_left=20)
print(round(r.edge, 4), round(r.return_per_day, 6))  # 0.04 0.002083
```

## Tests

```bash
python3 -m pytest -q
```

## License

MIT
