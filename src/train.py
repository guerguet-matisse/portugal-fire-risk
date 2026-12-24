"""Train and compare models with a time-based split.

Train: up to 2021. Validation: 2022-2023. Test: 2024-2025, used only with
--test, once every modelling choice is final.

Usage: python src/train.py [--test]
"""
import argparse

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier, early_stopping
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from dataset import FEATURES, OUT as DATASET
from fwi import FWI_FEATURES


def scores(y, p) -> dict:
    top = np.argsort(-np.asarray(p), kind="stable")[: len(p) // 20]
    return {"PR-AUC": average_precision_score(y, p), "ROC-AUC": roc_auc_score(y, p),
            "Brier": brier_score_loss(y, p),
            "Recall@5%": np.asarray(y)[top].sum() / np.sum(y)}


def climatology(train, df):
    """Baseline: usual fire rate for this municipality and this month."""
    key = [train.muni_code, train.date.dt.month]
    month = train.groupby(train.date.dt.month).target.mean()
    g = train.groupby(key).target.agg(["sum", "size"])
    g["p"] = (g["sum"] + 30 * month.reindex(g.index.get_level_values(1)).values) / (g["size"] + 30)
    return g.p.reindex(pd.MultiIndex.from_arrays([df.muni_code, df.date.dt.month])).values


def logit(x, y):
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(x, y)


def boost(train, val, features):
    m = LGBMClassifier(n_estimators=2000, learning_rate=0.03, num_leaves=31,
                       min_child_samples=200, subsample=0.8, subsample_freq=1,
                       colsample_bytree=0.8, reg_lambda=5, random_state=0, verbose=-1)
    return m.fit(train[features], train.target, eval_X=val[features], eval_y=val.target,
                 eval_metric="average_precision", callbacks=[early_stopping(100, verbose=False)])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()

    df = pd.read_pickle(DATASET)
    train, val = df[df.year <= 2021], df[df.year.between(2022, 2023)]
    fwi_x = lambda d: np.log1p(d[["fwi"]])
    fwi_hist_x = lambda d: np.log1p(d[["fwi"]]).assign(hist=np.log(d.hist_rate))
    no_fwi = [f for f in FEATURES if f not in FWI_FEATURES]
    models = {
        "FWI alone": (logit(fwi_x(train), train.target), fwi_x),
        "FWI + local history": (logit(fwi_hist_x(train), train.target), fwi_hist_x),
        "Logistic regression": (logit(train[FEATURES], train.target), lambda d: d[FEATURES]),
        "LightGBM without FWI": (boost(train, val, no_fwi), lambda d: d[no_fwi]),
        "LightGBM": (boost(train, val, FEATURES), lambda d: d[FEATURES]),
    }
    gbm = models["LightGBM"][0]

    sets = {"validation 2022-2023": val}
    if a.test:
        sets["TEST 2024-2025"] = df[df.year >= 2024]
    for name, d in sets.items():
        res = {"Climatology": climatology(train, d)}
        res |= {k: m.predict_proba(x(d))[:, 1] for k, (m, x) in models.items()}
        print(f"\n{name}: {len(d)} rows, {d.target.mean():.2%} fire days")
        print(pd.DataFrame({k: scores(d.target, p) for k, p in res.items()}).T.round(4).to_string())
    imp = pd.Series(gbm.booster_.feature_importance("gain"), FEATURES)
    print(f"\nTop features (LightGBM, {gbm.best_iteration_} trees):")
    print((imp / imp.sum()).sort_values(ascending=False).head(8).map("{:.1%}".format).to_string())


if __name__ == "__main__":
    main()
