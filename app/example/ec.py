import json

import numpy as np
import pandas as pd
from fastapi import APIRouter

router = APIRouter(prefix="/example/ec")

CATEGORY_SHARES = {"食品": 0.45, "衣料品": 0.30, "家電": 0.25}
PERIOD_DAYS = 60


def mock_sales() -> pd.DataFrame:
    """Mock data: daily sales per category, 2026-01-01 to 2026-04-29.

    The seed and the dates are fixed so the values are reproducible.
    """
    rng = np.random.default_rng(42)
    dates = pd.date_range("2026-01-01", "2026-04-29", freq="D", name="date")
    weekday = np.array([1.0, 0.95, 0.95, 1.0, 1.1, 1.3, 1.25])[dates.dayofweek]
    trend = np.linspace(0.9, 1.2, len(dates))
    sales = {}
    for category, share in CATEGORY_SHARES.items():
        noise = rng.normal(1.0, 0.08, len(dates))
        sales[category] = (
            (1_000_000 * share * weekday * trend * noise).round().astype(int)
        )
    return pd.DataFrame(sales, index=dates)


def stats(frame: pd.DataFrame) -> dict:
    total = int(frame.sum().sum())
    return {
        "start": frame.index[0].strftime("%Y-%m-%d"),
        "end": frame.index[-1].strftime("%Y-%m-%d"),
        "days": len(frame),
        "total": total,
        "daily_average": round(total / len(frame)),
    }


@router.get("/daily")
def daily() -> list[dict]:
    """Total daily sales of the last 60 days, with a 7-day moving average."""
    total = mock_sales().sum(axis=1)
    df = pd.DataFrame({"sales": total, "sales_ma7": total.rolling(7).mean().round()})
    df = df.iloc[-PERIOD_DAYS:].reset_index()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return json.loads(df.to_json(orient="records"))


@router.get("/summary")
def summary() -> dict:
    """Totals of the last 60 days and of all days, and the change of the daily average."""
    sales = mock_sales()
    period = stats(sales.iloc[-PERIOD_DAYS:])
    overall = stats(sales)
    return {
        "period": period,
        "all": overall,
        "change_rate": round(period["daily_average"] / overall["daily_average"] - 1, 4),
    }


@router.get("/by-category")
def by_category() -> list[dict]:
    """Sales per category over the last 60 days, largest first."""
    totals = mock_sales().iloc[-PERIOD_DAYS:].sum().sort_values(ascending=False)
    return [{"category": name, "sales": int(value)} for name, value in totals.items()]
