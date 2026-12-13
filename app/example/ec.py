import json

import numpy as np
import pandas as pd
from fastapi import APIRouter

router = APIRouter(prefix="/example/ec")


def mock_daily_sales() -> pd.DataFrame:
    """Mock data: 60 days of daily sales. The seed and the dates are fixed."""
    rng = np.random.default_rng(42)
    dates = pd.date_range("2026-03-01", periods=60, freq="D")
    weekday = np.array([1.0, 0.95, 0.95, 1.0, 1.1, 1.3, 1.25])[dates.dayofweek]
    trend = np.linspace(1.0, 1.2, len(dates))
    noise = rng.normal(1.0, 0.08, len(dates))
    sales = (1_000_000 * weekday * trend * noise).round().astype(int)
    return pd.DataFrame({"date": dates, "sales": sales})


@router.get("/daily")
def daily() -> list[dict]:
    df = mock_daily_sales()
    df["sales_ma7"] = df["sales"].rolling(7).mean().round()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    # to_json turns NaN into null; the first 6 days have no 7-day average.
    return json.loads(df.to_json(orient="records"))
