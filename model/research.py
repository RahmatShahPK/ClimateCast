"""Multi-horizon weather model benchmark with time-ordered validation and uncertainty.

The synthetic fixture is deliberately not evidence of real-world accuracy.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from model.train import synthetic_data, prepare, metrics

ROOT = Path(__file__).resolve().parents[1]
HORIZONS = (1, 6, 24)
MODEL_NAMES = ("persistence", "seasonal", "ridge", "boosting")
FEATURES = ["current", "lag_1", "lag_2", "lag_3", "lag_6", "lag_12", "lag_24",
            "lag_48", "lag_72", "mean_24", "std_24", "mean_72", "target_hour_sin", "target_hour_cos", "target_year_sin", "target_year_cos"]

def supervised(data: pd.DataFrame, horizon: int) -> pd.DataFrame:
    if horizon not in HORIZONS:
        raise ValueError(f"Horizon must be one of {HORIZONS}.")
    prepare(data)  # Reuse strict timestamp and temperature validation.
    df = data[["timestamp", "temperature_c"]].copy()
    df["timestamp"] = pd.to_datetime(df.timestamp, utc=True)
    df["temperature_c"] = pd.to_numeric(df.temperature_c)
    df = df.sort_values("timestamp").reset_index(drop=True)
    if len(df) < 24*30:
        raise ValueError("The benchmark requires at least 30 days of contiguous hourly observations.")
    df["current"] = df.temperature_c
    for lag in (1,2,3,6,12,24,48,72):
        df[f"lag_{lag}"] = df.temperature_c.shift(lag)
    for window in (24,72):
        df[f"mean_{window}"] = df.temperature_c.rolling(window).mean()
    df["std_24"] = df.temperature_c.rolling(24).std()
    df["seasonal"] = df.temperature_c.shift(24-horizon)
    df["target_time"] = df.timestamp + pd.Timedelta(hours=horizon)
    df["target"] = df.temperature_c.shift(-horizon)
    hour = 2*np.pi*df.target_time.dt.hour/24
    year = 2*np.pi*(df.target_time.dt.dayofyear-1)/365.2425
    df["target_hour_sin"], df["target_hour_cos"] = np.sin(hour), np.cos(hour)
    df["target_year_sin"], df["target_year_cos"] = np.sin(year), np.cos(year)
    return df.dropna().reset_index(drop=True)

def partitions(df):
    # Purge rows whose labels reach the first origin of the next window.
    v_start = df.timestamp.iloc[int(len(df)*0.60)]
    t_start = df.timestamp.iloc[int(len(df)*0.80)]
    train = df[(df.timestamp < v_start) & (df.target_time < v_start)]
    valid = df[(df.timestamp >= v_start) & (df.target_time < t_start)]
    test = df[df.timestamp >= t_start]
    if min(len(train),len(valid),len(test)) < 30:
        raise ValueError("Not enough samples after chronological purging.")
    return train, valid, test

def residual_radius(actual, estimate, coverage=.90):
    """Finite-sample rank quantile of absolute calibration residuals."""
    errors = np.sort(np.abs(np.asarray(actual)-np.asarray(estimate)))
    rank = min(len(errors), math.ceil((len(errors)+1)*coverage))
    return float(errors[rank-1])

def benchmark_horizon(data, horizon):
    train, valid, test = partitions(supervised(data,horizon))
    def fit_predict(estimator):
        with threadpool_limits(limits=2):
            estimator.fit(train[FEATURES], train.target)
            return estimator.predict(valid[FEATURES]), estimator.predict(test[FEATURES])
    predictions = {
        "persistence": (valid.current.to_numpy(), test.current.to_numpy()),
        "seasonal": (valid.seasonal.to_numpy(), test.seasonal.to_numpy()),
        "ridge": fit_predict(make_pipeline(StandardScaler(), Ridge(alpha=10))),
        "boosting": fit_predict(HistGradientBoostingRegressor(max_iter=130,max_leaf_nodes=15,
                                                            l2_regularization=0.5,random_state=42))
    }
    results={}
    for name,(v,p) in predictions.items():
        radius=residual_radius(valid.target,v)
        results[name]={"validation":metrics(valid.target,v),"test":metrics(test.target,p),
                       "interval_half_width_c":round(radius,4),
                       "test_coverage_pct":round(float(np.mean(np.abs(test.target.to_numpy()-p)<=radius)*100),2)}
    winner=min(MODEL_NAMES,key=lambda name:results[name]["validation"]["mae_c"])
    estimate=predictions[winner][1]
    radius=residual_radius(valid.target,predictions[winner][0])
    n=min(96,len(test))
    sample=[]
    for i in range(len(test)-n,len(test)):
        sample.append({"time":test.target_time.iloc[i].isoformat(),"actual":round(float(test.target.iloc[i]),3),
                       **{name:round(float(predictions[name][1][i]),3) for name in MODEL_NAMES},
                       "lower":round(float(estimate[i]-radius),3),"upper":round(float(estimate[i]+radius),3)})
    return {"horizon_hours":horizon,"selected_model":winner,"models":results,"sample":sample,
            "train_rows":len(train),"validation_rows":len(valid),"test_rows":len(test),
            "train_last_target":train.target_time.iloc[-1].isoformat(),
            "validation_first_origin":valid.timestamp.iloc[0].isoformat(),
            "validation_last_target":valid.target_time.iloc[-1].isoformat(),
            "test_first_origin":test.timestamp.iloc[0].isoformat()}

def climate_summary(data):
    series=data.copy()
    series["timestamp"]=pd.to_datetime(series.timestamp,utc=True)
    series["temperature_c"]=pd.to_numeric(series.temperature_c)
    grouped=series.groupby(series.timestamp.dt.strftime("%Y-%m")).temperature_c.agg(["mean","min","max","count"])
    return [{"month":str(idx),"mean":round(float(row["mean"]),2),"min":round(float(row["min"]),2),
             "max":round(float(row["max"]),2),"count":int(row["count"])} for idx,row in grouped.iterrows()]

def benchmark(data, source="Synthetic demonstration"):
    return {"schema_version":2,"source":source,"observations":len(data),
            "horizons":{str(h):benchmark_horizon(data,h) for h in HORIZONS},
            "monthly":climate_summary(data),"features":FEATURES,
            "interval_nominal_coverage_pct":90,
            "method":"60/20/20 chronological origin split with boundary purging; selected by validation MAE; residual-calibrated intervals"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--csv",type=Path)
    p.add_argument("--output",type=Path,default=ROOT/"model"/"research.json")
    a=p.parse_args()
    data=pd.read_csv(a.csv) if a.csv else synthetic_data(hours=24*365)
    source="User-provided hourly CSV (provenance not independently verified)" if a.csv else "Synthetic demonstration"
    report=benchmark(data,source)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print("Horizon | Selected by validation | Test MAE | Empirical interval coverage")
    for h,result in report["horizons"].items():
        m=result["selected_model"]
        print(f"{h:>7} | {m:<22} | {result['models'][m]['test']['mae_c']:.4f} | {result['models'][m]['test_coverage_pct']:.2f}%")
if __name__=="__main__":main()
