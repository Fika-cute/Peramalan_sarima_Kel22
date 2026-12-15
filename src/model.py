import itertools
import warnings

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import adfuller, kpss

S = 12


def stationarity(y: pd.Series) -> dict:
    adf_p = adfuller(y.dropna(), autolag="AIC", result_object=True).pvalue
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        kpss_p = kpss(y.dropna(), regression="c", nlags="auto")[1]
    return {"ADF p-value": float(adf_p), "KPSS p-value": float(kpss_p)}


def _fit(y, order, sorder):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return SARIMAX(
            y,
            order=order,
            seasonal_order=sorder + (S,),
            enforce_stationarity=False,
            enforce_invertibility=False,
        ).fit(disp=False, maxiter=80)


def search_table(y, max_pq=2, max_PQ=1) -> pd.DataFrame:
    """Coba semua kombinasi orde SARIMA, urutkan dari AIC terkecil (terbaik)."""
    rows = []
    for d, D, p, q, P, Q in itertools.product(
        (0, 1), (0, 1), range(max_pq + 1), range(max_pq + 1), range(max_PQ + 1), range(max_PQ + 1)
    ):
        if P == 0 and D == 0 and Q == 0:  # wajib ada komponen musiman
            continue
        try:
            res = _fit(y, (p, d, q), (P, D, Q))
        except Exception:
            continue
        rows.append({"order": (p, d, q), "sorder": (P, D, Q), "aic": float(res.aic)})
    if not rows:
        raise ValueError("Tidak ada kombinasi orde SARIMA yang berhasil dilatih pada data ini.")
    return pd.DataFrame(rows).sort_values("aic").reset_index(drop=True)


def search_order(y, max_pq=2, max_PQ=1):
    """Orde terbaik (AIC terkecil) dari search_table."""
    best = search_table(y, max_pq, max_PQ).iloc[0]
    return best["order"], best["sorder"]


def stationarity_table(y: pd.Series) -> pd.DataFrame:
    """Uji ADF & KPSS pada data asli, setelah d=1, dan setelah d=1 + D=1 (musiman)."""
    return pd.DataFrame(
        {
            "Data Asli": stationarity(y),
            "Setelah d=1": stationarity(y.diff().dropna()),
            "Setelah d=1, D=1": stationarity(y.diff().diff(S).dropna()),
        }
    ).round(4)


def metrics(actual, pred, naive_pred=None) -> dict:
    a, p = np.asarray(actual, dtype=float), np.asarray(pred, dtype=float)
    err = a - p
    ape = np.abs(err / a) * 100
    smape = np.mean(2.0 * np.abs(err) / (np.abs(a) + np.abs(p))) * 100
    mae = float(np.mean(np.abs(err)))
    out = {
        "MAPE (%)": float(np.mean(ape)),
        "MdAPE (%)": float(np.median(ape)),
        "sMAPE (%)": float(smape),
        "RMSE": float(np.sqrt(np.mean(err ** 2))),
        "MAE": mae,
    }
    if naive_pred is not None:
        mae_naive = float(np.mean(np.abs(a - np.asarray(naive_pred, dtype=float))))
        out["MASE"] = mae / mae_naive if mae_naive > 0 else 0.0
    return out


def ljung_box(res, lags=24):
    resid = res.resid.iloc[S + 1 :]
    lag = min(lags, max(1, len(resid) // 3))
    return float(acorr_ljungbox(resid, lags=[lag])["lb_pvalue"].iloc[0])


def seasonal_naive(train: pd.Series, n: int) -> np.ndarray:
    last = train.iloc[-S:].to_numpy()
    return np.resize(last, n)


def evaluate(y, order, sorder, test_size=24, use_log=True):
    """Latih di y[:-test], uji di y[-test:] (skala asli)."""
    tr, te = y.iloc[:-test_size], y.iloc[-test_size:]
    res = _fit(tr, order, sorder)
    fc = res.get_forecast(test_size).predicted_mean
    inv = np.exp if use_log else (lambda x: x)
    actual, pred = inv(te), inv(fc)
    base = inv(pd.Series(seasonal_naive(tr, test_size), index=te.index))
    m_sarima = metrics(actual, pred, base)
    m_base = metrics(actual, base, base)
    return {
        "actual": actual,
        "pred": pred,
        "naive": base,
        "sarima": m_sarima,
        "baseline": m_base,
    }


def forecast(y, order, sorder, horizon=12, use_log=True):
    res = _fit(y, order, sorder)
    idx = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(), periods=horizon, freq="MS")
    fc = res.get_forecast(horizon)
    ci = fc.conf_int(alpha=0.05)
    inv = np.exp if use_log else (lambda x: x)
    out = pd.DataFrame(
        {"forecast": inv(fc.predicted_mean), "lower": inv(ci.iloc[:, 0]), "upper": inv(ci.iloc[:, 1])},
        index=idx,
    )
    return res, out


if __name__ == "__main__":
    from .preprocess import load_data, prepare

    y = prepare(load_data(), 2016, True)
    print("Stationarity:", stationarity(y))
    o, so = search_order(y.iloc[:-24])
    print("Order:", o, so)
    r = evaluate(y, o, so, 24, True)
    print("SARIMA:", r["sarima"])
    print("Naive :", r["baseline"])
    res, fc = forecast(y, o, so, 12, True)
    print("Ljung-Box p:", ljung_box(res))
    print(fc.head())
