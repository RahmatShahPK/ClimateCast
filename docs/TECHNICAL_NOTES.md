# Technical notes

## Problem
Weather applications should offer a usable forecast interface while distinguishing externally generated operational forecasts from machine-learning experiments. The project studies an interpretable one-step temperature forecasting approach and exposes its evaluation transparently.

## Design
The browser is a static, responsive application with distinct forecast and model-lab views. Weather requests use HTTPS and location search results are rendered as text, not HTML. External errors switch to an explicitly labelled demo. Abort controllers cancel superseded requests and impose a timeout. The demo does not silently present fake live values. Forecast CSV uses Celsius even when the UI displays Fahrenheit. The chart is drawn locally on Canvas, with equivalent tabular data for exact values.

## Data model
The optional SQLite database has an observations table: location coordinate key (TEXT), timestamp (TEXT, UTC from archive), temperature_c (REAL), composite primary key (location,timestamp). An upsert makes repeated imports idempotent. The export includes the requested time interval only, not unrelated historical imports. It does not ship real historical observations in the repository.

## Machine-learning protocol
1. Sort timestamps, reject gaps, duplicates and non-finite values.
2. Derive features from the forecast origin, plus future hour-of-day which is known in advance. Target: temperature at origin + 1 hour.
3. Drop incomplete lag and target rows; split chronologically by sample.
4. Fit StandardScaler and fixed-alpha Ridge on training data only.
5. Evaluate each held-out one-step prediction using past observed temperatures, with no future-temperature features. Compare to persistence.

For n test points, MAE = mean(abs(actual - prediction)); RMSE = sqrt(mean((actual - prediction)^2)). Lower is better; RMSE penalizes large errors more. Model selection was not tuned on the holdout.

The synthetic generator combines daily/seasonal cycles and autocorrelated random variation, making it useful for verifying the implementation but unrealistically controlled as a test of actual weather. It cannot establish operational forecast accuracy. The simulation results must not be cited as a verified historical-weather benchmark.

## Verification
Run the test commands from the README. Optional browser smoke tests mock external forecast and geocoding services; a separate internet-connected manual test is needed to validate the live provider endpoints and current access conditions.

## Portfolio discussion
Explain why chronological splitting is needed, why persistence is a reasonable short-horizon baseline, how lag features avoid future-data leakage, and the difference between a one-step statistical model and a seven-day provider forecast. This is a new AI-assisted portfolio implementation related to an earlier weather forecasting project; review and adapt the source and be prepared to explain your own contributions. Do not present it as the original degree project.

## Version 2.0 research extension

The independent benchmark in model/research.py predicts 1, 6 and 24 hours into the future, each with a direct estimator. Its features are causal: current observed temperature, lags through 72h, trailing mean and standard deviation, and cyclical known target calendar features. For a horizon h <= 24, the daily seasonal baseline uses temperature at origin + h - 24 hours. At 24h this equals persistence. Each horizon uses purged chronological train/validation/test partitions. Ridge uses standardized training features; histogram gradient boosting handles nonlinear features without normalization. Validation MAE selects the preferred algorithm; the test set is only used for reporting. The displayed band is point prediction plus/minus a radius estimated from validation residuals. This is empirical calibration, not a guarantee for serially dependent weather series.

The lab displays test error, test coverage, partition sizes, 96 held-out prediction rows and dataset monthly profiles. The JSON also includes all model metrics and validation/test boundary timestamps. The two forecasting experiments are separate from the external 7-day forecast source.

Potential further research: implement rolling-origin evaluation across multiple seasons, compare independent station measurements, include atmospheric variables, develop a separate calibration window, compare quantile regression and add probabilistic calibration metrics.
