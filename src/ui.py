"""Tema, kartu, dan pembungkus grafik supaya tampilan seragam di semua halaman."""
import html

import plotly.graph_objects as go
import streamlit as st

# Warna dengan arti tetap di seluruh dashboard
INK = "#1B2A41"      # data aktual
ACCENT = "#E4572E"   # prediksi / ramalan SARIMA (warna cabai)
MUTED = "#8D99AE"    # pembanding (Naive)
TRAIN = "#C5CCDA"    # data latih / histori
GOOD = "#2A9D8F"
WARN = "#F2A541"
BAD = "#D64045"
GRID = "#EEF0F5"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, .stApp, [class*="css"] { font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif; }
.stApp { background: #F5F6FA; color: #1B2A41; }
[data-testid="stHeader"] { background: transparent; }
.main .block-container { max-width: 1180px; padding: 1.2rem 1.5rem 3rem; }
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E6E9F0; }
section[data-testid="stSidebar"] .block-container { padding-top: 1.2rem; }
h1, h2, h3 { color: #1B2A41; letter-spacing: -0.01em; }
.brand { display:flex; align-items:center; gap:10px; margin-bottom:6px; }
.brand-logo { width:36px; height:36px; border-radius:10px; background:linear-gradient(135deg,#E4572E,#F2A541);
  display:flex; align-items:center; justify-content:center; font-size:19px; }
.brand-name { font-weight:700; font-size:1.02rem; line-height:1.1; }
.brand-sub { font-size:.74rem; color:#6B7690; }
.side-label { font-size:.72rem; font-weight:600; letter-spacing:.06em; color:#6B7690; text-transform:uppercase; margin:14px 0 2px; }

.hero { background:linear-gradient(120deg,#1B2A41 0%,#2D4263 60%,#3B5B87 100%); color:#fff; border-radius:16px;
  padding:22px 26px; margin-bottom:18px; }
.hero h1 { color:#fff; font-size:1.55rem; margin:0 0 4px; padding:0; }
.hero p { color:#C9D3E6; margin:0; font-size:.92rem; }
.chips { display:flex; flex-wrap:wrap; gap:8px; margin-top:14px; }
.chip { background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.2); color:#fff; border-radius:999px;
  padding:4px 12px; font-size:.78rem; }

.page-title { font-size:1.5rem; font-weight:700; margin:0 0 2px; }
.page-sub { color:#5A6580; font-size:.92rem; margin-bottom:16px; }

.kpi { background:#fff; border:1px solid #E6E9F0; border-radius:14px; padding:14px 16px; height:100%;
  box-shadow:0 1px 2px rgba(27,42,65,.04); }
.kpi-label { font-size:.78rem; color:#6B7690; font-weight:500; }
.kpi-value { font-size:1.6rem; font-weight:700; margin:2px 0 4px; font-variant-numeric:tabular-nums; line-height:1.15; }
.kpi-note { font-size:.78rem; color:#5A6580; }
.badge { display:inline-block; font-size:.72rem; font-weight:600; padding:2px 9px; border-radius:999px; margin-top:2px; }
.t-good { background:#DDF3F0; color:#14705F; } .t-warn { background:#FDEBCF; color:#8A5A0B; }
.t-bad { background:#FADADB; color:#9B1C21; } .t-neutral { background:#E9ECF3; color:#3C4864; }
.kpi.accent { border-top:3px solid #E4572E; }

.chart-card { background:#fff; border:1px solid #E6E9F0; border-radius:14px; padding:14px 18px 6px; margin:14px 0 6px;
  box-shadow:0 1px 2px rgba(27,42,65,.04); }
.chart-title-row { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px; }
.chart-title { font-size:1rem; font-weight:600; }
.chart-tag { font-size:.72rem; font-weight:500; color:#3C4864; background:#E9ECF3; padding:2px 9px; border-radius:999px; }
.chart-desc { font-size:.85rem; color:#5A6580; margin-top:4px; }
.chart-how { font-size:.82rem; color:#3C4864; background:#F5F6FA; border-radius:8px; padding:6px 10px; margin-top:8px; }
.insight { background:#FFF6F2; border-left:4px solid #E4572E; border-radius:8px; padding:10px 14px; margin:2px 0 14px;
  font-size:.9rem; color:#3B2A25; }

.callout { border-radius:12px; padding:12px 16px; margin:8px 0 14px; font-size:.92rem; line-height:1.55; }
.callout.info { background:#EAF1FB; border:1px solid #CFDDF3; color:#1E3A5F; }
.callout.good { background:#E6F5F2; border:1px solid #BFE5DE; color:#0F5A4C; }
.callout.warn { background:#FFF4E0; border:1px solid #F7DBA8; color:#7A4F08; }
.callout.bad { background:#FDECEC; border:1px solid #F5C6C8; color:#8E1B20; }

.flow { display:flex; flex-wrap:wrap; align-items:center; gap:6px; margin:6px 0 18px; }
.node { background:#fff; border:1px solid #E6E9F0; border-radius:12px; padding:8px 12px; font-size:.8rem; font-weight:500;
  display:flex; align-items:center; gap:8px; }
.node b { background:#1B2A41; color:#fff; border-radius:50%; width:22px; height:22px; display:inline-flex;
  align-items:center; justify-content:center; font-size:.72rem; }
.node.key { border-color:#E4572E; background:#FFF6F2; } .node.key b { background:#E4572E; }
.arrow { color:#9AA5B8; font-size:.95rem; }

.stage-head { display:flex; align-items:center; gap:12px; margin:22px 0 6px; }
.stage-num { background:#1B2A41; color:#fff; border-radius:12px; width:38px; height:38px; display:flex;
  align-items:center; justify-content:center; font-weight:700; flex-shrink:0; }
.stage-num.key { background:#E4572E; }
.stage-title { font-size:1.12rem; font-weight:700; }
.stage-tag { font-size:.74rem; color:#6B7690; }
.mini { font-size:.74rem; font-weight:600; letter-spacing:.05em; text-transform:uppercase; color:#6B7690; margin:8px 0 2px; }
.mini-body { font-size:.92rem; color:#27334D; line-height:1.55; }

div[data-testid="stMetric"] { background:#fff; border:1px solid #E6E9F0; border-radius:12px; padding:10px 14px; }
button[kind], div.stDownloadButton > button { min-height: 42px; border-radius:10px; }
[data-testid="stDataFrame"] { border:1px solid #E6E9F0; border-radius:10px; overflow:hidden; }

@media (max-width: 768px) {
  .main .block-container { padding: .75rem .9rem 2rem; }
  div[data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .65rem !important; }
  div[data-testid="stHorizontalBlock"] > div[data-testid="column"] { min-width: 145px !important; flex: 1 1 46% !important; }
  .hero h1 { font-size: 1.2rem; } .kpi-value { font-size: 1.3rem; } .arrow { display:none; }
}
"""


def esc(x) -> str:
    return html.escape(str(x))


def fmt(x, d: int = 0) -> str:
    """Angka format Indonesia: 36.458 / 7,75."""
    return f"{x:,.{d}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def apply_theme():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def html_block(s: str):
    """Tampilkan HTML satu baris (tanpa indentasi supaya tidak dianggap blok kode markdown)."""
    st.markdown(" ".join(s.split()), unsafe_allow_html=True)


def page_header(title: str, sub: str = ""):
    html_block(f"<div class='page-title'>{esc(title)}</div><div class='page-sub'>{esc(sub)}</div>")


def hero(title: str, sub: str, chips: list):
    chips_html = "".join(f"<span class='chip'>{esc(c)}</span>" for c in chips)
    html_block(f"<div class='hero'><h1>{esc(title)}</h1><p>{esc(sub)}</p><div class='chips'>{chips_html}</div></div>")


def kpi(label: str, value: str, note: str = "", tone: str = "", badge: str = "", accent: bool = False):
    badge_html = f"<span class='badge t-{tone}'>{esc(badge)}</span>" if badge else ""
    note_html = f"<div class='kpi-note'>{esc(note)}</div>" if note else ""
    cls = "kpi accent" if accent else "kpi"
    html_block(
        f"<div class='{cls}'><div class='kpi-label'>{esc(label)}</div>"
        f"<div class='kpi-value'>{esc(value)}</div>{badge_html}{note_html}</div>"
    )


def callout(text: str, tone: str = "info"):
    """text boleh berisi <b>…</b>; pastikan nilai dari pengguna sudah di-esc oleh pemanggil."""
    html_block(f"<div class='callout {tone}'>{text}</div>")


def show_chart(fig: go.Figure, title: str, kind: str, desc: str, how: str = "", insight: str = "",
               ytitle: str = "", height: int = 380, legend: bool = True,
               hover: str = "x unified", date_x: bool = True, ytick: str = ",.0f"):
    """Kartu grafik: judul + jenis + apa isinya + cara membaca, lalu grafik, lalu kesimpulan otomatis."""
    how_html = f"<div class='chart-how'><b>Cara membaca:</b> {how}</div>" if how else ""
    html_block(
        f"<div class='chart-card'><div class='chart-title-row'><span class='chart-title'>{title}</span>"
        f"<span class='chart-tag'>{kind}</span></div><div class='chart-desc'>{desc}</div>{how_html}</div>"
    )
    fig.update_layout(
        height=height,
        yaxis_title=ytitle,
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, system-ui, sans-serif", color=INK, size=12),
        margin=dict(l=10, r=14, t=30, b=10),
        hovermode=hover,
        separators=",.",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=11)),
        hoverlabel=dict(bgcolor="#fff", font_size=12),
    )
    fig.update_xaxes(showgrid=False, linecolor="#D5DAE5", automargin=True)
    if date_x:
        fig.update_xaxes(hoverformat="%b %Y")
    fig.update_yaxes(showgrid=True, gridcolor=GRID, zeroline=False, automargin=True, tickformat=ytick)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "responsive": True})
    if insight:
        html_block(f"<div class='insight'><b>Kesimpulan:</b> {insight}</div>")


ID_MON = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def bln(d) -> str:
    """Tanggal -> 'Mei 2021'."""
    return f"{ID_MON[d.month - 1]} {d.year}"


def plain_chart(fig: go.Figure, height: int = 240):
    """Grafik kecil tanpa kartu (dipakai di halaman alur)."""
    fig.update_layout(
        height=height, template="plotly_white", paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, system-ui, sans-serif", color=INK, size=11), separators=",.",
        margin=dict(l=10, r=10, t=10, b=10), hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickformat=",.0f")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def table(df, decimals=0, special=None, **kw):
    """Tabel berindeks bulan: indeks jadi 'Mei 2021', angka berformat Indonesia (special = {kolom: jumlah desimal})."""
    df = df.copy()
    df.index = [bln(d) for d in df.index]
    df.index.name = "Bulan"
    special = special or {}
    st.dataframe(df.style.format({c: (lambda v, d=special.get(c, decimals): fmt(v, d)) for c in df.columns}),
                 use_container_width=True, **kw)
