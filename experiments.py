import sys
import time
import warnings
warnings.filterwarnings("ignore")
import numpy as np
from statsmodels.tsa.stattools import acf
from src import model as M
from src.preprocess import load_data, prepare

raw = load_data()
T = 24
start = int(sys.argv[1])
y, ex = prepare(raw, start, "dummy", True)
ex_tr = ex.iloc[:-T]
t0 = time.time()
# kandidat orde kecil, termasuk airline model klasik (0,1,1)(0,1,1)
cands = [((0, 1, 1), (0, 1, 1)), ((1, 1, 1), (0, 1, 1)), ((2, 1, 0), (0, 1, 1)),
         ((1, 1, 0), (1, 1, 0)), ((0, 1, 1), (1, 1, 1)), ((1, 1, 1), (1, 1, 1)),
         ((2, 1, 1), (0, 1, 1)), ((1, 1, 2), (0, 1, 1))]
for o, so in cands:
    res = M._fit(y.iloc[:-T], ex_tr, o, so)
    ev = M.evaluate(y, ex, o, so, T, True)
    r = res.resid.iloc[13:]
    ac = acf(r, nlags=12)
    print(f"{start} {o}{so} AIC={res.aic:.1f} MAPE={ev['sarima']['MAPE (%)']:.2f} "
          f"naive={ev['baseline']['MAPE (%)']:.2f} LB={M.ljung_box(res):.3f} acf1={ac[1]:.2f} acf12={ac[12]:.2f} t={time.time()-t0:.0f}s", flush=True)
