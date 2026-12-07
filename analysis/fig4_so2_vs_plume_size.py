"""
Figure 4 - SO2 emission rate vs plume size in the camera image.

x = non-ash emission (plume) coverage of the nearest camera image (± 30 min),
as % of the image. Plume coverage exists only for CLEAR images (the analysis
sheet leaves it blank when the view is occluded), so every point is a
clear-sky scan and is drawn in the Clear colour. Polynomial fits of the
orders in FIT_ORDERS are drawn over the points.

Run:  python3 fig4_so2_vs_plume_size.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle as fs

# ==========================================================================
# SETTINGS - edit these
# ==========================================================================
OUTPUT_NAME = 'fig4_so2_vs_plume_size'
INSTRUMENT = 'CLNE'                # 'CLNE' or 'CLES'
INCLUDE_ZERO_COVERAGE = False      # False = only images where a plume was detected (> 0 %)
MAX_COVERAGE = None                # e.g. 8 to drop images with coverage above 8 %

FIT_ORDERS = [1, 2]                # polynomial orders to draw; [] for none
FIT_STYLE = {1: dict(color='#1f1f1d', linestyle='-'),     # neutral inks so colour = sky only
             2: dict(color='#8a8984', linestyle='--')}
FIT_LINE_WIDTH = 3.4
SHOW_EQUATIONS = True

POINT_SIZE = 36
POINT_ALPHA = 0.55
POINT_LABEL = 'DOAS scan'

X_LIMITS = None                    # None = 0 to just past the largest coverage
Y_LIMITS = (0, 16)
X_LABEL = 'Plume Size as Share of Image (%)'
Y_LABEL = 'SO₂ Emission Rate (kg/s)'
LEGEND_LOC = 'right'
WRITE_FIT_CSV = True               # coefficients + R² to figures/<OUTPUT_NAME>_fits.csv
FIGSIZE = fs.FIGSIZE
fs.FONT_SIZE = 28
# ==========================================================================
fs.apply_style()

d = fs.load_doas()
img = fs.load_images()
m = fs.match_scans(d, img, cols=('sky', 'plume_coverage_pct'))
pc = m[(m['inst'] == INSTRUMENT) & m['plume_coverage_pct'].notna()]
n_zero = int((pc['plume_coverage_pct'] == 0).sum())
if not INCLUDE_ZERO_COVERAGE:
    pc = pc[pc['plume_coverage_pct'] > 0]
if MAX_COVERAGE is not None:
    pc = pc[pc['plume_coverage_pct'] <= MAX_COVERAGE]
x, y = pc['plume_coverage_pct'].values, pc['so2'].values
print(f'{INSTRUMENT}: {len(pc):,} scans, {pc["t_img"].nunique()} images, {pc["day"].nunique()} days'
      f'  (zero-coverage scans {"included" if INCLUDE_ZERO_COVERAGE else f"excluded: {n_zero}"})')

fig, ax = plt.subplots(figsize=FIGSIZE, layout='constrained')
ax.scatter(x, y, s=POINT_SIZE, color=fs.CLEAR, alpha=POINT_ALPHA, linewidths=0, rasterized=True)
handles = [Line2D([], [], marker='o', color=fs.CLEAR, alpha=0.8, linestyle='none', markersize=8,
                  label=POINT_LABEL)]


def sgn(v, f):
    return f'{"+" if v >= 0 else "−"} {abs(v):{f}}'


ordinal = {1: '1st', 2: '2nd', 3: '3rd'}
rows = []
xx = np.linspace(0 if INCLUDE_ZERO_COVERAGE else max(x.min(), 0), x.max() * 1.02, 300)
for deg in FIT_ORDERS:
    p = np.polyfit(x, y, deg)
    r2 = 1 - np.sum((y - np.polyval(p, x)) ** 2) / np.sum((y - y.mean()) ** 2)
    st = FIT_STYLE.get(deg, dict(color=fs.INK2, linestyle=':'))
    ax.plot(xx, np.polyval(p, xx), linewidth=FIT_LINE_WIDTH, zorder=4, **st)
    terms = [f'{p[-1]:.2f}'] + [f'{sgn(c, ".3f" if k > 1 else ".2f")}·x' + ('²' if k == 2 else '³' if k == 3 else '')
                                for k, c in zip(range(1, deg + 1), p[-2::-1])]
    lab = f'{ordinal.get(deg, f"{deg}th")} order'
    if SHOW_EQUATIONS:
        lab += f':  SO₂ = {" ".join(terms)}    R² = {r2:.3f}'
    handles.append(Line2D([], [], linewidth=FIT_LINE_WIDTH, label=lab, **st))
    rows.append(dict(instrument=INSTRUMENT, order=deg, coefficients_high_to_low=np.round(p, 5).tolist(),
                     r2=round(r2, 5), n_scans=len(pc), n_images=pc['t_img'].nunique(), n_days=pc['day'].nunique()))
    print(f'  order {deg}: coefficients {np.round(p, 4).tolist()}  R² = {r2:.4f}')

ax.legend(handles=handles, loc=LEGEND_LOC)
ax.set_xlim(*(X_LIMITS or (0, np.ceil(x.max()) + 0.5)))
ax.set_ylim(*Y_LIMITS)
ax.set_xlabel(X_LABEL)
ax.set_ylabel(Y_LABEL)

if WRITE_FIT_CSV and rows:
    fs.OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(fs.OUT_DIR / f'{OUTPUT_NAME}_fits.csv', index=False)
fs.finish(fig, OUTPUT_NAME)
