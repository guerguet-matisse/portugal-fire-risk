# portugal-fire-risk

Daily wildfire risk prediction for Portuguese municipalities.

**Status:** in progress (step 3: comparison with the FWI).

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

## Tests

```bash
pytest
```
