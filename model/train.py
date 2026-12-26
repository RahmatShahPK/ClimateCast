"""Reproducible next-hour temperature forecasting experiment (UTC hourly data)."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import mean_absolute_error, mean_squared_error

ROOT = Path(__file__).resolve().parents[1]

def synthetic_data(hours: int = 24 * 180, seed: int = 42) -> pd.DataFrame:
    """Simulated daily and seasonal cycles; NOT measured weather."""
    rng = np.random.default_rng(seed)
    t = np.arange(hours)
    noise = np.zeros(hours)
    for i in range(1, hours):
        noise[i] = 0.78 * noise[i-1] + rng.normal(0, 0.65)
    temperature = 23 + 6*np.sin(2*np.pi*(t-8)/24) + 4*np.sin(2*np.pi*t/(24*180)) + noise
    return pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=hours, freq="h", tz="UTC"),
                         "temperature_c": temperature})

def prepare(data: pd.DataFrame) -> pd.DataFrame:
    df = data[["timestamp", "temperature_c"]].copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="raise")
    df["temperature_c"] = pd.to_numeric(df["temperature_c"], errors="raise")
    df = df.sort_values("timestamp").reset_index(drop=True)
    if not np.isfinite(df["temperature_c"]).all():
        raise ValueError("Temperatures must be finite.")
    if df["timestamp"].isna().any() or df["timestamp"].duplicated().any() or not df["timestamp"].diff().dropna().eq(pd.Timedelta(hours=1)).all():
        raise ValueError("Timestamps must be unique and exactly one hour apart.")
    if len(df) < 240:
        raise ValueError("Use at least 240 consecutive hourly observations.")
    df["current"] = df["temperature_c"]
    for lag in (1, 2, 3, 6, 12, 24):
        df[f"lag_{lag}"] = df["temperature_c"].shift(lag)
    target_time = df["timestamp"] + pd.Timedelta(hours=1)
    phase = 2*np.pi*target_time.dt.hour/24
    df["hour_sin"], df["hour_cos"] = np.sin(phase), np.cos(phase)
    df["target_time"] = target_time
    df["target"] = df["temperature_c"].shift(-1)
    return df.dropna().reset_index(drop=True)

FEATURES = ["current", "lag_1", "lag_2", "lag_3", "lag_6", "lag_12", "lag_24", "hour_sin", "hour_cos"]

def metrics(y, prediction):
    return {"mae_c": round(float(mean_absolute_error(y, prediction)), 4),
            "rmse_c": round(float(np.sqrt(mean_squared_error(y, prediction))), 4)}

def evaluate(data: pd.DataFrame, source: str = "synthetic demonstration"):
    df = prepare(data)
    split = int(len(df)*0.8)
    train, test = df.iloc[:split], df.iloc[split:]
    model = make_pipeline(StandardScaler(), Ridge(alpha=10))
    model.fit(train[FEATURES], train["target"])
    pred = model.predict(test[FEATURES])
    baseline = test["current"].to_numpy()
    sample = [{"time": i.isoformat(), "actual": round(float(a), 2),
               "model": round(float(p), 2), "persistence": round(float(b), 2)}
              for i, a, p, b in zip(test["target_time"].iloc[-72:], test["target"].iloc[-72:], pred[-72:], baseline[-72:])]
    return {"source": source, "horizon_hours": 1, "train_rows": len(train), "test_rows": len(test),
            "train_end": train["target_time"].iloc[-1].isoformat(), "test_start": test["target_time"].iloc[0].isoformat(),
            "model": metrics(test["target"], pred), "persistence": metrics(test["target"], baseline),
            "sample": sample, "features": FEATURES}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="CSV with timestamp and temperature_c columns; consecutive UTC hours")
    parser.add_argument("--output", type=Path, default=ROOT/"model"/"evaluation.json")
    args = parser.parse_args()
    df = pd.read_csv(args.csv) if args.csv else synthetic_data()
    report = evaluate(df, "user-provided hourly CSV (provenance not independently verified)" if args.csv else "synthetic demonstration")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k != "sample"}, indent=2))

if __name__ == "__main__":
    main()
