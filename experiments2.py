import warnings
warnings.filterwarnings("ignore")
import numpy as np
from src import model as M
from src.preprocess import load_data, prepare

raw = load_data()
y, ex = prepare(raw, 2000, "dummy", True)
cands = [("d1D1 airline", (0, 1, 1), (0, 1, 1)), ("d1D1 (1,1,1)(0,1,1)", (1, 1, 1), (0, 1, 1)),
         ("d0D1 (1,0,1)(0,1,1)", (1, 0, 1), (0, 1, 1)), ("d0D1 (2,0,0)(0,1,1)", (2, 0, 0), (0, 1, 1)),
         ("d0D1 (1,0,0)(1,1,1)", (1, 0, 0), (1, 1, 1))]
# jendela uji 12 bulan, akhir pada: 2019-02, 2023-09, 2025-09, 2026-09
ends = ["2019-02-01", "2023-09-01", "2025-09-01", "2026-09-01"]
for name, o, so in cands:
    row = []
    for e in ends:
        idx = y.index.get_loc(e) + 1
        yy, ee = y.iloc[:idx], ex.iloc[:idx]
        ev = M.evaluate(yy, ee, o, so, 12, True)
        row.append(f"{ev['sarima']['MAPE (%)']:.2f}/{ev['baseline']['MAPE (%)']:.2f}")
    print(f"{name:22s}", "  ".join(f"{e[:7]}:{r}" for e, r in zip(ends, row)), flush=True)
print("format: SARIMA/naive MAPE")
