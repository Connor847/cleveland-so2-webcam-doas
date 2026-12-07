"""
Figure 3 - SO2 emission rate vs wind speed with logarithmic fits.

Fits  SO2 = a + b * ln(wind speed)  (ordinary least squares) separately to
clear-sky and cloudy-sky scans, and optionally to all scans. Diamonds are the
median SO2 in each wind band.

Run:  python3 fig3_wind_so2_logfit.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle as fs

# ==========================================================================
# SETTINGS - edit these
# ==========================================================================
OUTPUT_NAME = 'fig3_wind_vs_so2_logfit'
INSTRUMENT = 'CLNE'               # 'CLNE' or 'CLES'
MONTHS = None                     # e.g. [5, 6, 7, 8, 9] for May-Sep; None = all months

FIT_GROUPS = ['Clear', 'Cloudy']  # add 'All' for a fit to every scan
ALL_COLOR = '#2b2a27'
FIT_LINE_WIDTH = 3.2
FIT_X_MAX = 35                    # fits drawn up to this wind speed (or the data max)

SHOW_POINTS = True
POINT_SIZE = 10
POINT_ALPHA = {'Clear': 0.35, 'Cloudy': 0.22}
POINTS_ON_TOP = 'Clear'           # which group is drawn last (on top)

SHOW_MEDIANS = True
MEDIAN_BIN_WIDTH = 2              # m/s
MEDIAN_MIN_N = 15                 # minimum scans in a band to show its median
MEDIAN_BY_SKY = False             # True = separate clear / cloudy medians in sky colours
MEDIAN_SKY_OFFSET = 0.18          # side-by-side shift of clear/cloudy medians (fraction of a band)

SHOW_LOW_WIND_LINE = True         # orange straight line over the low-wind section
LOW_LINE_WS = (0, 10)             # m/s range of the orange line
LOW_LINE_FIT_TO = 'medians'       # 'medians' = fit to the band medians in that range; 'scans' = fit to every scan
LOW_LINE_COLOR = '#E8871E'        # orange
LOW_LINE_SHOW_R2 = False          # show R² for the orange line in the legend

SHOW_MEDIAN_LOG_FIT = False        # log curve SO2 = a + b*ln(wind) fitted to the band medians (diamonds)
MEDIAN_LOG_WS = (0, 35)           # m/s range of medians used, and of the drawn curve
MEDIAN_LOG_COLOR = '#1f1f1d'      # black, to match the median diamonds

LOG_X = False                     # True = logarithmic wind axis (fits become straight lines)
X_LIMITS = (0, 35)                # used when LOG_X is False
X_LIMITS_LOG = (0.4, 40)
X_TICKS_LOG = [0.5, 1, 2, 5, 10, 20, 35]
Y_LIMITS = (0, 28)
X_LABEL = 'Wind speed (m/s)'
Y_LABEL = 'SO₂ emission rate (kg/s)'
SHOW_EQUATIONS = True             # equation + R² in the legend
LEGEND_LOC = 'upper left'
FIGSIZE = fs.FIGSIZE
fs.FONT_SIZE = 32
# ==========================================================================
fs.apply_style()

d = fs.load_doas()
img = fs.load_images()
m = fs.match_scans(d, img)
g = m[m['inst'] == INSTRUMENT].copy()
if MONTHS:
    g = g[g['t'].dt.month.isin(MONTHS)]
g['lnws'] = np.log(g['ws'])
print(f'{INSTRUMENT}: {len(g):,} scans  ({(g.sky == "Clear").sum():,} clear, {(g.sky == "Cloudy").sum():,} cloudy)')

colors = dict(fs.SKY_COLOR, All=ALL_COLOR)
labels = {'Clear': f'{fs.SKY_LABEL["Clear"]} sky', 'Cloudy': f'{fs.SKY_LABEL["Cloudy"]} sky', 'All': 'All scans'}


def subset(grp):
    return g if grp == 'All' else g[g['sky'] == grp]


fits = {}
for grp in FIT_GROUPS:
    gg = subset(grp)
    b, a = np.polyfit(gg['lnws'], gg['so2'], 1)
    pred = a + b * gg['lnws']
    r2 = 1 - ((gg['so2'] - pred) ** 2).sum() / ((gg['so2'] - gg['so2'].mean()) ** 2).sum()
    fits[grp] = dict(a=a, b=b, r2=r2, x0=gg['ws'].min(), x1=gg['ws'].max(), n=len(gg))
    print(f'  {grp:6s}: SO2 = {a:.3f} + {b:.3f}·ln(ws)   R² = {r2:.3f}   n = {len(gg):,}')

fig, ax = plt.subplots(figsize=FIGSIZE, layout='constrained')
handles = []

if SHOW_POINTS:
    order = [k for k in ['Cloudy', 'Clear'] if k != POINTS_ON_TOP] + [POINTS_ON_TOP]
    for grp in order:
        gg = subset(grp)
        ax.scatter(gg['ws'], gg['so2'], s=POINT_SIZE, color=fs.SKY_COLOR[grp],
                   alpha=POINT_ALPHA.get(grp, 0.3), linewidths=0, rasterized=True)

for grp in FIT_GROUPS:
    f = fits[grp]
    x0 = max(f['x0'], np.exp(-f['a'] / f['b']) if f['b'] > 0 else f['x0'])   # start where fit >= 0
    xx = np.geomspace(x0, min(f['x1'], FIT_X_MAX), 300)
    ax.plot(xx, f['a'] + f['b'] * np.log(xx), color=colors[grp], linewidth=FIT_LINE_WIDTH, zorder=4)
    lab = labels[grp]
    if SHOW_EQUATIONS:
        lab += f':  SO₂ = {f["a"]:.2f} + {f["b"]:.2f}·ln(wind)   R² = {f["r2"]:.2f}'
    handles.append(Line2D([], [], color=colors[grp], linewidth=FIT_LINE_WIDTH,
                          label=lab.replace('= -', '= −').replace('+ -', '− ')))

if SHOW_MEDIANS:
    bins = np.arange(0, g['ws'].max() + MEDIAN_BIN_WIDTH, MEDIAN_BIN_WIDTH)
    groups = [('Clear', fs.SKY_COLOR['Clear']), ('Cloudy', fs.SKY_COLOR['Cloudy'])] if MEDIAN_BY_SKY \
        else [('All', 'white')]
    for grp, fc in groups:
        gg = subset(grp)
        med = gg.groupby(pd.cut(gg['ws'], bins), observed=True)['so2'].agg(['median', 'size'])
        med = med[med['size'] >= MEDIAN_MIN_N]
        mx = np.array([iv.mid for iv in med.index])
        if grp != 'All':
            shift = MEDIAN_SKY_OFFSET * (-1 if grp == 'Clear' else 1)
            mx = mx * (1 + 0.15 * shift) if LOG_X else mx + shift * MEDIAN_BIN_WIDTH
        ec = fs.INK if fc == 'white' else 'white'
        ax.scatter(mx, med['median'], s=80, marker='D', color=fc, edgecolors=ec, linewidths=1.8, zorder=5)
        lab = (f'Median SO₂ per {MEDIAN_BIN_WIDTH:g} m/s wind band' if grp == 'All'
               else f'{labels[grp]} median per {MEDIAN_BIN_WIDTH:g} m/s band')
        handles.append(Line2D([], [], marker='D', color=fc, markeredgecolor=ec, markeredgewidth=1.8,
                              linestyle='none', markersize=9, label=lab))

if SHOW_LOW_WIND_LINE:
    lo_ws, hi_ws = LOW_LINE_WS
    if LOW_LINE_FIT_TO == 'medians':
        bins = np.arange(0, g['ws'].max() + MEDIAN_BIN_WIDTH, MEDIAN_BIN_WIDTH)
        med = g.groupby(pd.cut(g['ws'], bins), observed=True)['so2'].agg(['median', 'size'])
        med = med[med['size'] >= MEDIAN_MIN_N]
        lx = np.array([iv.mid for iv in med.index])
        keep = (lx > lo_ws) & (lx <= hi_ws)
        lx, ly = lx[keep], med['median'].values[keep]
        what = 'medians'
    else:
        sel = (g['ws'] > lo_ws) & (g['ws'] <= hi_ws)
        lx, ly = g.loc[sel, 'ws'].values, g.loc[sel, 'so2'].values
        what = 'scans'
    lb, la = np.polyfit(lx, ly, 1)
    lr2 = 1 - ((ly - (la + lb * lx)) ** 2).sum() / ((ly - ly.mean()) ** 2).sum()
    print(f'  Linear fit to {what}, {lo_ws}-{hi_ws} m/s ({len(lx):,} points): '
          f'SO2 = {la:.3f} + {lb:.3f}·ws   R² = {lr2:.3f}')
    xx = np.array([lo_ws, hi_ws], float)
    ax.plot(xx, la + lb * xx, color=LOW_LINE_COLOR, linewidth=FIT_LINE_WIDTH, zorder=6)
    lab = f'Fit to medians, {lo_ws:g}–{hi_ws:g} m/s'
    if SHOW_EQUATIONS:
        lab += f':  SO₂ = {la:.2f} + {lb:.2f}·wind'
        if LOW_LINE_SHOW_R2:
            lab += f'   R² = {lr2:.2f}'
    handles.insert(len(FIT_GROUPS), Line2D([], [], color=LOW_LINE_COLOR, linewidth=FIT_LINE_WIDTH,
                                           label=lab.replace('= -', '= −').replace('+ -', '− ')))

if SHOW_MEDIAN_LOG_FIT:
    bins = np.arange(0, g['ws'].max() + MEDIAN_BIN_WIDTH, MEDIAN_BIN_WIDTH)
    med = g.groupby(pd.cut(g['ws'], bins), observed=True)['so2'].agg(['median', 'size'])
    med = med[med['size'] >= MEDIAN_MIN_N]
    lx = np.array([iv.mid for iv in med.index])
    keep = (lx > MEDIAN_LOG_WS[0]) & (lx <= MEDIAN_LOG_WS[1])
    lx, ly = lx[keep], med['median'].values[keep]
    mb_, ma_ = np.polyfit(np.log(lx), ly, 1)
    mr2 = 1 - ((ly - (ma_ + mb_ * np.log(lx))) ** 2).sum() / ((ly - ly.mean()) ** 2).sum()
    print(f'  Log fit to {len(lx)} medians, {MEDIAN_LOG_WS[0]}-{MEDIAN_LOG_WS[1]} m/s: '
          f'SO2 = {ma_:.3f} + {mb_:.3f}·ln(ws)   R² = {mr2:.3f}')
    x0 = max(MEDIAN_LOG_WS[0], np.exp(-ma_ / mb_) if mb_ > 0 else 0.1, 0.1)   # start where the fit >= 0
    xx = np.geomspace(x0, min(MEDIAN_LOG_WS[1], X_LIMITS[1]), 300)
    ax.plot(xx, ma_ + mb_ * np.log(xx), color=MEDIAN_LOG_COLOR, linewidth=FIT_LINE_WIDTH, zorder=6)
    lab = 'Medians'
    if SHOW_EQUATIONS:
        lab += f':  SO₂ = {ma_:.2f} + {mb_:.2f}·ln(wind)   R² = {mr2:.2f}'
    pos = len(FIT_GROUPS) + (1 if SHOW_LOW_WIND_LINE else 0)
    handles.insert(pos, Line2D([], [], color=MEDIAN_LOG_COLOR, linewidth=FIT_LINE_WIDTH,
                               label=lab.replace('= -', '= −').replace('+ -', '− ')))

ax.legend(handles=handles, loc=LEGEND_LOC, handlelength=2.6)
ax.set_ylim(*Y_LIMITS)
ax.set_ylabel(Y_LABEL)
if LOG_X:
    ax.set_xscale('log')
    ax.set_xlim(*X_LIMITS_LOG)
    ax.set_xticks(X_TICKS_LOG, [f'{v:g}' for v in X_TICKS_LOG])
    ax.minorticks_off()
    ax.set_xlabel(X_LABEL.replace(')', ', log scale)'))
else:
    ax.set_xlim(*X_LIMITS)
    ax.set_xlabel(X_LABEL)

fs.finish(fig, OUTPUT_NAME + ('_logx' if LOG_X else ''))
