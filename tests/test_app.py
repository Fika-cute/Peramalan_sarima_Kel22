from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PAGES = [
    "Ringkasan",
    "Tujuan & Alur Perhitungan",
    "Data & Input",
    "Eksplorasi",
    "Model & Diagnostik",
    "Evaluasi Metrik",
    "Peramalan",
]


def test_all_pages():
    for page in PAGES:
        at = AppTest.from_file(APP, default_timeout=900).run()
        at.sidebar.radio[0].set_value(page).run()
        assert not at.exception, f"{page}: {at.exception}"
