# portugal-fire-risk

Daily wildfire risk prediction for Portuguese municipalities.

**Status:** in progress (step 1: fire data).

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Data

```bash
python src/fires.py
```

Downloads fire records from the [ICNF web service](https://fogos.icnf.pt/localizador/webserviceocorrencias.asp),
removes duplicates and impossible coordinates, and writes `data/processed/fires.csv`.

## Tests

```bash
pytest
```
