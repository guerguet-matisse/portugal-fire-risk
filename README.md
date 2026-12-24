# portugal-fire-risk

Daily wildfire risk prediction for Portuguese municipalities.

**Status:** in progress (model frozen, interactive map ready).

![Map of fire risk on 29 July 2025, with actual fires](reports/map.png)

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Data

```bash
python src/fires.py
python src/weather.py
```

The first script downloads fire records from the [ICNF web service](https://fogos.icnf.pt/localizador/webserviceocorrencias.asp),
removes duplicates and impossible coordinates, and writes `data/processed/fires.csv`.

The second script adds daily ERA5 weather from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
The free API has a daily quota: if it is reached, run the script again the next day to resume.

## Models

```bash
python src/dataset.py
python src/train.py
```

One row per municipality and day. Target: at least one fire of 1 ha or more.
The model is compared with the Canadian Fire Weather Index (FWI), computed in `src/fwi.py`.
The split follows time: training up to 2021, validation on 2022-2023, final test on 2024-2025.

## Results

Final test on 2024-2025 (203,218 municipality-days, 1.03% with a fire of 1 ha or more),
run once after the model was frozen:

| Model | PR-AUC | ROC-AUC | Fires in the top 5% riskiest rows |
|---|---|---|---|
| FWI alone | 0.028 | 0.765 | 15% |
| Climatology (municipality and month) | 0.069 | 0.843 | 36% |
| FWI + local history | 0.117 | 0.884 | 43% |
| Logistic regression | 0.149 | 0.884 | 47% |
| **LightGBM** | **0.144** | **0.905** | **49%** |

LightGBM beats "FWI + local history" by 23% in PR-AUC (95% interval: +6% to +47%).

Limits:
- logistic regression is on par with LightGBM, slightly ahead in PR-AUC;
- the highest risks are overestimated (top 1%: 30% predicted, 22% observed);
- weather is observed (ERA5), so scores with real forecasts would be lower;
- the FWI uses daily extremes instead of noon weather.

Full output: `reports/results.txt`.

## Map

```bash
python src/webdata.py
python src/predict.py
python -m http.server -d web
```

Then open http://localhost:8000. `webdata.py` builds the 2024-2025 replay (once after training),
`predict.py` makes the 7-day forecast. A GitHub Action rebuilds the forecast every morning.

Municipality boundaries: CAOP, Direção-Geral do Território, via
[caop_GeoJSON](https://github.com/nmota/caop_GeoJSON), simplified.

## Tests

```bash
pytest
```
