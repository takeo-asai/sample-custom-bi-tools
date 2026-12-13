from typing import Annotated

import numpy as np
import pandas as pd
from fastapi import APIRouter, Query

from .ec import mock_sales

router = APIRouter(prefix="/example/ec-analysis")

AVERAGE_ORDER_VALUE = {"食品": 3_000, "衣料品": 8_000, "家電": 25_000}

# Whole weeks, so that every period has the same number of each weekday. The previous period
# of the same length must fit in the mock data (119 days).
Days = Annotated[int, Query(ge=7, le=56, multiple_of=7)]


def mock_traffic() -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Mock data: daily sales and orders per category, and sessions (visits), same dates as the sales.

    Orders are the sales divided by an average order value. The seed is fixed.
    """
    sales = mock_sales()
    rng = np.random.default_rng(7)
    orders = pd.DataFrame(
        {
            category: (sales[category] / value * rng.normal(1.0, 0.05, len(sales)))
            .round()
            .astype(int)
            for category, value in AVERAGE_ORDER_VALUE.items()
        },
        index=sales.index,
    )
    weekday = np.array([1.0, 1.0, 1.0, 1.0, 1.05, 1.15, 1.1])[sales.index.dayofweek]
    trend = np.linspace(0.95, 1.1, len(sales))
    sessions = (10_000 * weekday * trend * rng.normal(1.0, 0.06, len(sales))).round()
    return sales, orders, pd.Series(sessions.astype(int), index=sales.index)


def split(frame: pd.DataFrame | pd.Series, days: int):
    """The last `days` rows, and the `days` rows before them."""
    return frame.iloc[-days:], frame.iloc[-2 * days : -days]


def date_text(index: pd.DatetimeIndex) -> list[str]:
    return index.strftime("%Y-%m-%d").tolist()


@router.get("/summary")
def summary(days: Days = 28) -> dict:
    """Sales, orders and conversion rate (orders / sessions) of the last `days` days and the days before."""
    sales, orders, sessions = mock_traffic()
    result: dict = {"days": days}
    sales_now, sales_before = split(sales.sum(axis=1), days)
    orders_now, orders_before = split(orders.sum(axis=1), days)
    sessions_now, sessions_before = split(sessions, days)
    result["start"], result["end"] = date_text(sales_now.index[[0, -1]])
    result["sales"] = {
        "current": int(sales_now.sum()),
        "previous": int(sales_before.sum()),
    }
    result["orders"] = {
        "current": int(orders_now.sum()),
        "previous": int(orders_before.sum()),
    }
    result["cvr"] = {
        "current": round(float(orders_now.sum() / sessions_now.sum()), 5),
        "previous": round(float(orders_before.sum() / sessions_before.sum()), 5),
    }
    return result


@router.get("/daily-by-category")
def daily_by_category(days: Days = 28) -> list[dict]:
    """Daily sales per category of the last `days` days."""
    sales, _, _ = mock_traffic()
    now, _ = split(sales, days)
    return [
        {"date": date, "sales": {c: int(v) for c, v in row.items()}}
        for date, (_, row) in zip(date_text(now.index), now.iterrows())
    ]


@router.get("/by-category")
def by_category(days: Days = 28) -> list[dict]:
    """Sales and orders per category of the last `days` days, and the sales of the days before, largest first."""
    sales, orders, _ = mock_traffic()
    sales_now, sales_before = split(sales, days)
    orders_now, _ = split(orders, days)
    rows = [
        {
            "category": category,
            "sales": int(sales_now[category].sum()),
            "previous_sales": int(sales_before[category].sum()),
            "orders": int(orders_now[category].sum()),
        }
        for category in sales.columns
    ]
    return sorted(rows, key=lambda row: row["sales"], reverse=True)


@router.get("/weekly")
def weekly(days: Days = 28) -> list[dict]:
    """Sales, orders, sessions and conversion rate per week (7 days, the last week ends on the last day)."""
    sales, orders, sessions = mock_traffic()
    sales_now, _ = split(sales.sum(axis=1), days)
    orders_now, _ = split(orders.sum(axis=1), days)
    sessions_now, _ = split(sessions, days)
    rows = []
    for start in range(0, days, 7):
        week = slice(start, start + 7)
        week_sales = int(sales_now.iloc[week].sum())
        week_orders = int(orders_now.iloc[week].sum())
        week_sessions = int(sessions_now.iloc[week].sum())
        rows.append(
            {
                "week_start": sales_now.index[start].strftime("%Y-%m-%d"),
                "sales": week_sales,
                "orders": week_orders,
                "sessions": week_sessions,
                "cvr": round(week_orders / week_sessions, 5),
            }
        )
    return rows
