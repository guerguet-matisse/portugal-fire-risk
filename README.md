# Portugal Fire Risk

[![Daily forecast](https://github.com/guerguet-matisse/portugal-fire-risk/actions/workflows/daily.yml/badge.svg)](https://github.com/guerguet-matisse/portugal-fire-risk/actions/workflows/daily.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Daily wildfire risk forecasts for the 278 municipalities of mainland Portugal, from open data to a live interactive map.

**[Open the live map](https://guerguet-matisse.github.io/portugal-fire-risk/)** (English and Portuguese) | **[Read the report](reports/report.pdf)** (PDF, 6 pages)

![Fire risk on 29 July 2025, with the fires that actually occurred](reports/map.png)

*Estimated risk on 29 July 2025. Circles show the fires of 1 ha or more that actually occurred.*

## Overview

**Question.** What is the probability that a fire of 1 hectare or more starts in a given municipality on a given day, and does a machine learning model improve on the Canadian Fire Weather Index (FWI), a standard measure of fire danger?

**Answer.** On two unseen years (2024-2025), a gradient boosting model improves PR-AUC by 23% over a baseline combining the FWI with local fire history (95% interval: +6% to +47%). A logistic regression using the same features performs on par with it.

## Data

| Source | Content | Volume |
|---|---|---|
| [ICNF](https://fogos.icnf.pt/localizador/webserviceocorrencias.asp) | Rural fire records, 2013-2025 | 162,605 fires |
| [ERA5 via Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) | Daily temperature, humidity, wind, rain and evapotranspiration | 137 grid cells of 0.25° |
| [CAOP](https://github.com/nmota/caop_GeoJSON) | Municipality boundaries (Direção-Geral do Território) | 278 municipalities |

The resulting table has 1.2 million rows, one per municipality and day. Fires are rare: 1.6% of rows are positive.

## Method

```mermaid
flowchart LR
    A[ICNF fires] --> C[Municipality-day table]
    B[ERA5 weather] --> F[FWI and drought features] --> C
    C --> D[Models] --> E[Time-based evaluation]
    D --> G[7-day forecast] --> H[Interactive map]
    W[ECMWF forecast] --> G
```

- **Features (26).** Daily weather, 7 to 90-day aggregates, the six components of the FWI system, season, location, and the municipality's fire rate over previous years only.
- **FWI.** Implemented from the original equations. It reproduces the first day of the published reference table and has a rank correlation of 0.87 with the values recorded by ICNF.
- **Models.** Climatology, FWI, logistic regression and LightGBM.
- **Evaluation.** Training on 2014-2021, validation on 2022-2023, test on 2024-2025. The test set was used once, after the model was frozen. Confidence intervals come from a weekly block bootstrap.
- **Explanations.** SHAP values, grouped into six factors, are shown on the map for each prediction.

## Results

Test set, 2024-2025: 203,218 municipality-days, 1.03% positive.

| Model | PR-AUC | ROC-AUC | Recall in the top 5% |
|---|---|---|---|
| FWI alone | 0.028 | 0.765 | 15% |
| Climatology (municipality and month) | 0.069 | 0.843 | 36% |
| FWI + local history | 0.117 | 0.884 | 43% |
| Logistic regression | **0.149** | 0.884 | 47% |
| LightGBM (deployed) | 0.144 | **0.905** | **49%** |

*Recall in the top 5%: share of fire days found among the 5% of municipality-days ranked as most risky.*

The [report](reports/report.pdf) discusses these results in detail. The full output, with calibration and yearly scores, is in [`reports/results.txt`](reports/results.txt).

## Limitations

- LightGBM is not clearly better than logistic regression, which is slightly ahead in PR-AUC.
- The highest risks are overestimated: in the top 1%, the model predicts 30% on average and 22% is observed.
- The test uses reanalysed weather. Live forecasts add their own error, which has not been measured yet.
- The FWI is computed from daily extremes, as noon weather was not collected.
- Vegetation, land use and human activity are only captured indirectly, through location and fire history.

> This is a student research project, not an official warning system. For official fire danger, see [IPMA](https://www.ipma.pt/en/riscoincendio/rcm.pt/).

## Reproduce

Requires Python 3.12.

```bash
git clone https://github.com/guerguet-matisse/portugal-fire-risk.git
cd portugal-fire-risk
python -m venv .venv
.venv\Scripts\activate          # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt

python src/fires.py             # download and clean fire records
python src/weather.py           # download weather (resumable, about 3 days with the free quota)
python src/dataset.py           # build the training table
python src/train.py             # train and compare models on the validation set
python src/webdata.py           # build the 2024-2025 replay
python src/predict.py           # forecast the next 7 days
python -m http.server -d web    # open http://localhost:8000
```

Run the tests with `pytest`.

A GitHub Action rebuilds the forecast and the site every day. If the weather service is unavailable,
the site keeps the latest forecast and says so once it is more than a day old. Run
`python src/predict.py --save-history` every few months to refresh the stored weather of the past year.

## Repository structure

```text
src/        data collection, FWI, features, training and forecasting
tests/      unit tests
models/     frozen LightGBM model and municipality table
reports/    report (PDF), final test results and figures
web/        interactive map (static site)
.github/    daily forecast and deployment
```

## References

- Van Wagner, C. E. and Pickett, T. L. (1985). *Equations and FORTRAN program for the Canadian Forest Fire Weather Index System*. Canadian Forestry Service.
- Cortez, P. and Morais, A. (2007). *A Data Mining Approach to Predict Forest Fires using Meteorological Data*. EPIA 2007.
- Hersbach, H. et al. (2020). *The ERA5 global reanalysis*. Quarterly Journal of the Royal Meteorological Society.
- Ke, G. et al. (2017). *LightGBM: A Highly Efficient Gradient Boosting Decision Tree*. NeurIPS 2017.

## Author

**Matisse Guerguet**, student in artificial intelligence (France). [GitHub](https://github.com/guerguet-matisse)

Code released under the [MIT License](LICENSE). Data remain under the terms of their providers.
