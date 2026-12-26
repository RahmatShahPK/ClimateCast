# ClimateCast 2.0

### Weather Forecasting & Applied Machine Learning

**Weather intelligence dashboard · multi-horizon benchmark · historical analytics**

ClimateCast combines an interactive, responsive weather dashboard with a reproducible research pipeline for predicting hourly air temperature. It is a new, AI-assisted portfolio extension inspired by a BS Computer Science final-year project on weather forecasting, not a recovered copy of the original university submission.

## Experience the application

**Fastest way:** open `preview.html` in a desktop or mobile browser. This self-contained preview includes the synthetic weather dashboard and benchmark data; no installation is required. Its external live features need internet and browser CORS support.

For the full modular application, use Python 3.10+ in the project directory:

```bash
python -m http.server 8000
```

Open **http://localhost:8000**. Use the included Peshawar demo, choose another city or fetch a live provider forecast. Open **Research lab** to see model results at one, six and 24 hours.

## What makes this project distinctive?

| Forecast dashboard | Research lab |
|---|---|
| Location discovery and saved cities | Three forecast horizons (1h, 6h, 24h) |
| Provider conditions and 7-day outlook | Ridge and histogram gradient boosting |
| Interactive hourly temperature and rain charts | Persistence and seasonal baselines |
| Daily drill-down and chart hover values | Purged chronological train/validation/test split |
| Celsius/Fahrenheit toggle and CSV download | Validation-based model choice |
| Clearly labelled offline fallback | Empirical calibration intervals and coverage |
| Responsive, accessible design | Monthly summaries and prediction data export |

## System architecture

```mermaid
flowchart LR
    UI[Browser dashboard] --> GEO[Geocoding API]
    UI --> LIVE[Forecast API]
    UI --> DEMO[Synthetic forecast fallback]
    ARCHIVE[Historical reanalysis API] --> INGEST[Python archive client]
    INGEST --> DB[(SQLite cache)]
    INGEST --> CSV[Hourly CSV]
    SYNTH[Synthetic generator] --> PREP[Time-series features]
    CSV --> PREP
    PREP --> MODEL[4-model benchmark]
    MODEL --> CAL[Validation selection and intervals]
    CAL --> TEST[Held-out evaluation]
    TEST --> JSON[Research JSON]
    JSON --> LAB[Interactive research lab]
```

The independently fitted research models do **not** produce the live provider forecast.

## Research benchmark

### Reproduce the included experiment

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m model.research
python scripts/build_preview.py
```

The research benchmark creates a deterministic **synthetic dataset of 8,760 hourly observations** (random seed 42), then builds features from the current observation, lags up to 72 hours, trailing rolling statistics, and known calendar features.

The first approximately 60% of forecast origins are used for training, 20% for validation and 20% for held-out testing. Rows whose targets cross a partition boundary are purged. Each prediction uses observations available at its own forecast origin. Scaling for ridge is fitted only on the training set. Fixed hyperparameters are not optimized on test data.

Compare Ridge regression and histogram gradient boosting to two meaningful baselines: persistence and the previous day's same target hour. At the 24-hour horizon those two baselines are mathematically identical, so their identical scores are expected. The lowest validation MAE selects the highlighted model.

### Included test results (synthetic data)

| Horizon | Validation-selected model | Test MAE (°C) | Test RMSE (°C) | Persistence MAE (°C) | Empirical interval coverage |
|---|---|---:|---:|---:|---:|
| 1 hour | Ridge | 0.5373 | 0.6762 | 1.0922 | 91.20% |
| 6 hours | Ridge | 1.0473 | 1.3049 | 5.4432 | 89.35% |
| 24 hours | Persistence | 1.1366 | 1.4363 | 1.1366 | 90.02% |

The daily-seasonal baseline has MAE 1.1367°C for the six-hour task, making it a more meaningful comparator than persistence at that horizon.

These figures are **not operational weather accuracy claims.** They verify the implementation on a controlled simulation. The empirical intervals use the 90th-percentile absolute validation residual (finite-sample rank correction); reported coverage is observed on held-out data. Serial dependence and reuse of validation for model selection mean there is no formal 90% coverage guarantee. 

### Use real historical data

The historical archive script supports a coordinate and date range, stores rows in SQLite, and exports a consecutive hourly CSV.

```bash
python model/archive.py --latitude 34.015 --longitude 71.58 --start 2025-01-01 --end 2025-06-30
python -m model.research --csv history.csv
python scripts/build_preview.py
```

Or supply your own CSV containing `timestamp,temperature_c` columns and at least 30 days of unique, continuous, finite UTC hourly observations. Research JSON is regenerated from your file. The original one-hour-only experiment is also available as `python model/train.py`.

Historical archive values are gridded reanalysis, not independent weather station observations. Record the coordinates, retrieval date, data source and model version when reporting a real-data benchmark. Network access is needed for the archive request.

## Engineering and quality

- **Modularity:** Separate weather, visualization/UI, data ingestion, single-horizon and multi-horizon experiment modules.
- **Reliability:** API response validation, timeout and cancellation, synthetic fallback, duplicate-safe SQLite upserts.
- **Reproducibility:** Seeded simulation, explicit feature and time-split definitions, generated machine-readable evaluation.
- **Accessibility:** Native controls, keyboard-operable day cards, chart alternatives via data tables, visible focus styles.
- **Privacy:** Saved locations remain in local browser storage; no account or backend secrets required.
- **Extensibility:** Standalone preview generator and static deployment compatibility.

## Run tests

```bash
npm test
python -m unittest discover -s tests -p 'test_*.py'
```

The build passed **9 JavaScript and 11 Python unit tests**. The tests cover conversion, day selection, malformed data, CSV, favorites, SQLite upserts, horizon alignment, purged boundaries, uncertainty calibration and benchmark output.

Optional browser test (requires a Playwright Chromium installation):

```bash
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
```

Browser tests use mock API responses and check live interactions, fallback and mobile layout. The build environment lacks an installed Chromium binary, so visual browser tests and actual live API requests remain unverified. GitHub Actions runs automated unit tests and regenerates the benchmark.

## Repository structure

```
climatecast/
├── index.html                  # Responsive application
├── styles.css                  # Weather and research UI
├── app.js                      # UI state, charts, network orchestration
├── weather.js                  # Weather data, validation, CSV
├── preview.html                # Standalone offline-friendly preview
├── model/
│   ├── archive.py              # Archive API and SQLite
│   ├── train.py                # Original one-hour experiment
│   ├── research.py             # Multi-horizon benchmark
│   ├── evaluation.json         # Single-horizon metrics
│   └── research.json           # Full research results
├── scripts/build_preview.py    # Rebuild standalone preview
├── tests/                      # Unit tests and browser smoke test
├── docs/TECHNICAL_NOTES.md
└── .github/workflows/ci.yml
```

## Deployment and portfolio use

Upload the extracted files to a new GitHub repository (include hidden files such as .github and .gitignore). A static site host can publish the root directory; the forecasting scripts run separately in Python, generating the JSON used by the frontend.

Suggested repository name: **climatecast-weather-forecasting**

Suggested topics: `weather-forecasting`, `machine-learning`, `time-series`, `python`, `javascript`, `sqlite`, `data-visualization`.

Suggested description: **Weather intelligence dashboard and reproducible multi-horizon temperature forecasting benchmark with ML models, statistical baselines and uncertainty analysis.**

Review and adapt this project before listing it in a portfolio; be prepared to explain your own contributions and the research methodology. No source-code license has been selected; choose an appropriate license before inviting reuse.

## Data credits and limitations

Live forecasts, geocoding and historical reanalysis: [Open-Meteo](https://open-meteo.com/).
- [Forecast API](https://open-meteo.com/en/docs)
- [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [Geocoding API](https://open-meteo.com/en/docs/geocoding-api)

Review provider terms, attribution requirements and request limits before commercial deployment. The supplied datasets are synthetic. Validate the models using multiple real locations and seasons, independent stations, and rolling-origin experiments before making real-world accuracy claims. This is an educational project, not a service for safety-critical weather decisions.
