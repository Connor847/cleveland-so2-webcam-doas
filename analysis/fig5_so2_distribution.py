"""
Figure 5 - Density of SO2 emission rates under clear and cloudy skies.

For each scanner, every DOAS scan is labelled Clear or Cloudy from the nearest
camera image (within 30 min, same rule as the other figures). Each curve is a
kernel density estimate of that group's SO2 values, scaled so the area under
each curve is 1, so the shapes compare directly even though the groups differ
in size. Dashed lines mark each group's median.

GROUP_BY = 'day' labels whole local days instead: a day is Clear if at least
DAY_CLEAR_SHARE of its camera images are CLEAR, and all its scans take that label.

Run:  python3 fig5_so2_distribution.py
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle as fs

# ==========================================================================
# SETTINGS - edit these
# ==========================================================================
OUTPUT_NAME = 'fig5_so2_density_clear_vs_cloudy'
INSTRUMENTS = ['CLNE', 'CLES']        # one panel each
MONTHS = None                         # e.g. [5, 6, 7, 8, 9]; None = all months

GROUP_BY = 'scan'                     # 'scan' (nearest image) or 'day' (whole-day label)
DAY_CLEAR_SHARE = 0.5                 # used when GROUP_BY = 'day'

BANDWIDTH = None                      # kg/s; None = automatic (Silverman's rule on both groups together,
                                      # so clear and cloudy are smoothed equally), e.g. 0.3 for more detail
REFLECT_AT_ZERO = True                # keeps the curves from spilling below 0 kg/s
LOG_X = False                         # True = density of log10(SO2), drawn on a log axis

X_LIMITS = (0, 16)                    # kg/s
X_LIMITS_LOG = (0.3, 30)
X_TICKS_LOG = [0.5, 1, 2, 5, 10, 20]
Y_MAX = None                          # None = automatic
FILL_ALPHA = 0.18
LINE_WIDTH = 3

SHOW_MEDIANS = True
MEDIAN_LABEL_FORMAT = 'median {:.1f}'
MEDIAN_LABEL_SIZE = 22

X_LABEL = 'SO₂ Emission Rate (kg/s)'
Y_LABEL = 'Density'
SHOW_Y_TICKS = True                   # density values are rarely meaningful to an audience; False hides them
PANEL_TITLE_SIZE = 32                 # CLNE / CLES titles
LEGEND_COUNTS = True                  # scan counts (top legend: written in each panel)
LEGEND_POSITION = 'top'               # 'top' = one row above both panels; 'inside' = in the first panel
LEGEND_LOC = 'upper right'            # used when LEGEND_POSITION = 'inside'
TICK_STEP = 4                         # x-axis label every 4 kg/s (linear axis)
SHARE_Y = True
FIGSIZE = fs.FIGSIZE
fs.FONT_SIZE = 28                     # base text size (ticks, axis labels, legend)

# ==========================================================================
fs.apply_style()

d = fs.load_doas(positive_so2=LOG_X)
img = fs.load_images()
m = fs.match_scans(d, img)
if GROUP_BY == 'day':
    share = img.groupby('day')['sky'].apply(lambda s: (s == 'Clear').mean())
    m['sky'] = np.where(m['day'].map(share) >= DAY_CLEAR_SHARE, 'Clear', 'Cloudy')
if MONTHS:
    m = m[m['t'].dt.month.isin(MONTHS)]
m = m[m['so2'] >= 0]


def kde(v, grid, bw=None, reflect=False):
    """Gaussian kernel density estimate (no SciPy needed)."""
    v = np.asarray(v, float)
    if bw is None:
        sd = v.std(ddof=1)
        iqr = np.subtract(*np.percentile(v, [75, 25]))
        bw = 0.9 * min(sd, iqr / 1.34 if iqr > 0 else sd) * len(v) ** (-1 / 5)
    pts = np.concatenate([v, -v]) if reflect else v
    z = (grid[:, None] - pts[None, :]) / bw
    dens = np.exp(-0.5 * z ** 2).sum(1) / (len(v) * bw * np.sqrt(2 * np.pi))
    if reflect:
        dens[grid < 0] = 0
    return dens, bw


if LOG_X:
    grid = np.linspace(np.log10(X_LIMITS_LOG[0]), np.log10(X_LIMITS_LOG[1]), 600)
else:
    grid = np.linspace(X_LIMITS[0], X_LIMITS[1], 800)

fig, axes = plt.subplots(1, len(INSTRUMENTS), figsize=FIGSIZE, sharey=SHARE_Y, squeeze=False,
                         layout='constrained')
axes = axes[0]
ymax_seen = 0
medians = {}

for p, (ax, inst) in enumerate(zip(axes, INSTRUMENTS)):
    g = m[m['inst'] == inst]
    handles = []
    pooled = np.log10(g['so2'][g['so2'] > 0]) if LOG_X else g['so2']
    bw_panel = BANDWIDTH if BANDWIDTH is not None else kde(pooled.values, grid[:1])[1]
    for sky in ['Cloudy', 'Clear']:                      # clear drawn on top
        v = g.loc[g['sky'] == sky, 'so2'].values
        if len(v) < 5:
            continue
        x = np.log10(v) if LOG_X else v
        dens, bw = kde(x, grid, bw_panel, REFLECT_AT_ZERO and not LOG_X)
        xs = 10 ** grid if LOG_X else grid
        ax.fill_between(xs, dens, color=fs.SKY_COLOR[sky], alpha=FILL_ALPHA, linewidth=0, zorder=2)
        ax.plot(xs, dens, color=fs.SKY_COLOR[sky], linewidth=LINE_WIDTH, zorder=3)
        ymax_seen = max(ymax_seen, dens.max())
        med = float(np.median(v))
        medians[(inst, sky)] = med
        if SHOW_MEDIANS:
            ax.axvline(med, color=fs.SKY_COLOR[sky], linestyle='--', linewidth=2, zorder=4)
        lab = fs.SKY_LABEL[sky] + (f'  (n = {len(v):,})' if LEGEND_COUNTS and LEGEND_POSITION == 'inside' else '')
        handles.append(Line2D([], [], color=fs.SKY_COLOR[sky], linewidth=LINE_WIDTH, label=lab))
        print(f'{inst} {sky:6s}: n = {len(v):,}  median = {med:.2f}  mean = {v.mean():.2f}  '
              f'bandwidth = {bw:.3f}{" (log10 units)" if LOG_X else " kg/s"}')
    handles = handles[::-1]                              # Clear first in the legend
    if SHOW_MEDIANS:
        handles.append(Line2D([], [], color=fs.INK2, linestyle='--', linewidth=2, label='Median'))
    if LOG_X:
        ax.set_xscale('log')
        ax.set_xlim(*X_LIMITS_LOG)
        ax.set_xticks(X_TICKS_LOG, [f'{t:g}' for t in X_TICKS_LOG])
        ax.minorticks_off()
        ax.set_xlabel(X_LABEL.replace(')', ', log scale)'))
    else:
        ax.set_xlim(*X_LIMITS)
        ax.set_xticks(np.arange(X_LIMITS[0], X_LIMITS[1] + 0.01, TICK_STEP))
        ax.set_xlabel(X_LABEL)
    ax.set_title(inst, fontsize=PANEL_TITLE_SIZE, fontweight='bold', pad=10)
    ax.grid(axis='x', visible=False)
    if not SHOW_Y_TICKS:
        ax.set_yticks([])
    if LEGEND_POSITION == 'inside' and p == 0:
        ax.legend(handles=handles, loc=LEGEND_LOC)
    legend_handles = handles
    if LEGEND_COUNTS and LEGEND_POSITION == 'top':      # each panel shows its own scan counts
        n_cl, n_cd = int((g['sky'] == 'Clear').sum()), int((g['sky'] == 'Cloudy').sum())
        ax.text(0.97, 0.80, f'{n_cl:,} clear scans\n{n_cd:,} cloudy scans', transform=ax.transAxes,
                ha='right', va='top', fontsize=MEDIAN_LABEL_SIZE, color=fs.INK2, linespacing=1.4)

top = Y_MAX or ymax_seen * 1.2
for ax in axes:"""
Figure 5 - Density of SO2 emission rates under clear and cloudy skies.

For each scanner, every DOAS scan is labelled Clear or Cloudy from the nearest
camera image (within 30 min, same rule as the other figures). Each curve is a
kernel density estimate of that group's SO2 values, scaled so the area under
each curve is 1, so the shapes compare directly even though the groups differ
in size. Dashed lines mark each group's centre: the geometric (log) mean by
default, the same statistic the wind map uses (set CENTER_STAT to change it).

GROUP_BY = 'day' labels whole local days instead: a day is Clear if at least
DAY_CLEAR_SHARE of its camera images are CLEAR, and all its scans take that label.

Run:  python3 fig5_so2_distribution.py
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle as fs

# ==========================================================================
# SETTINGS - edit these
# ==========================================================================
OUTPUT_NAME = 'fig5_so2_density_clear_vs_cloudy'
INSTRUMENTS = ['CLNE', 'CLES']        # one panel each
MONTHS = None                         # e.g. [5, 6, 7, 8, 9]; None = all months

GROUP_BY = 'scan'                     # 'scan' (nearest image) or 'day' (whole-day label)
DAY_CLEAR_SHARE = 0.5                 # used when GROUP_BY = 'day'

BANDWIDTH = None                      # kg/s; None = automatic (Silverman's rule on both groups together,
                                      # so clear and cloudy are smoothed equally), e.g. 0.3 for more detail
REFLECT_AT_ZERO = True                # keeps the curves from spilling below 0 kg/s
LOG_X = False                         # True = density of log10(SO2), drawn on a log axis

X_LIMITS = (0, 16)                    # kg/s
X_LIMITS_LOG = (0.3, 30)
X_TICKS_LOG = [0.5, 1, 2, 5, 10, 20]
Y_MAX = None                          # None = automatic
FILL_ALPHA = 0.18
LINE_WIDTH = 3

SHOW_MEDIANS = True                   # dashed line + label for each group's centre
# Which centre the dashed line marks:
#   'geomean' - geometric mean = 10^(mean of log10 SO2), scans with SO2 > 0; matches the wind map
#   'median'  - middle value
#   'mean'    - ordinary average
CENTER_STAT = 'geomean'
CENTER_NAMES = {'geomean': 'Geometric mean', 'median': 'Median', 'mean': 'Mean'}
MEDIAN_LABEL_FORMAT = '{:.1f}'        # number written beside each dashed line
MEDIAN_LABEL_SIZE = 22

X_LABEL = 'SO₂ Emission Rate (kg/s)'
Y_LABEL = 'Density'
SHOW_Y_TICKS = True                   # density values are rarely meaningful to an audience; False hides them
PANEL_TITLE_SIZE = 32                 # CLNE / CLES titles
LEGEND_COUNTS = True                  # scan counts (top legend: written in each panel)
LEGEND_POSITION = 'top'               # 'top' = one row above both panels; 'inside' = in the first panel
LEGEND_LOC = 'upper right'            # used when LEGEND_POSITION = 'inside'
TICK_STEP = 4                         # x-axis label every 4 kg/s (linear axis)
SHARE_Y = True
FIGSIZE = fs.FIGSIZE
fs.FONT_SIZE = 28                     # base text size (ticks, axis labels, legend)

# ==========================================================================
fs.apply_style()

d = fs.load_doas(positive_so2=LOG_X)
img = fs.load_images()
m = fs.match_scans(d, img)
if GROUP_BY == 'day':
    share = img.groupby('day')['sky'].apply(lambda s: (s == 'Clear').mean())
    m['sky'] = np.where(m['day'].map(share) >= DAY_CLEAR_SHARE, 'Clear', 'Cloudy')
if MONTHS:
    m = m[m['t'].dt.month.isin(MONTHS)]
m = m[m['so2'] >= 0]


def kde(v, grid, bw=None, reflect=False):
    """Gaussian kernel density estimate (no SciPy needed)."""
    v = np.asarray(v, float)
    if bw is None:
        sd = v.std(ddof=1)
        iqr = np.subtract(*np.percentile(v, [75, 25]))
        bw = 0.9 * min(sd, iqr / 1.34 if iqr > 0 else sd) * len(v) ** (-1 / 5)
    pts = np.concatenate([v, -v]) if reflect else v
    z = (grid[:, None] - pts[None, :]) / bw
    dens = np.exp(-0.5 * z ** 2).sum(1) / (len(v) * bw * np.sqrt(2 * np.pi))
    if reflect:
        dens[grid < 0] = 0
    return dens, bw


if LOG_X:
    grid = np.linspace(np.log10(X_LIMITS_LOG[0]), np.log10(X_LIMITS_LOG[1]), 600)
else:
    grid = np.linspace(X_LIMITS[0], X_LIMITS[1], 800)

fig, axes = plt.subplots(1, len(INSTRUMENTS), figsize=FIGSIZE, sharey=SHARE_Y, squeeze=False,
                         layout='constrained')
axes = axes[0]
ymax_seen = 0
medians = {}

for p, (ax, inst) in enumerate(zip(axes, INSTRUMENTS)):
    g = m[m['inst'] == inst]
    handles = []
    pooled = np.log10(g['so2'][g['so2'] > 0]) if LOG_X else g['so2']
    bw_panel = BANDWIDTH if BANDWIDTH is not None else kde(pooled.values, grid[:1])[1]
    for sky in ['Cloudy', 'Clear']:                      # clear drawn on top
        v = g.loc[g['sky'] == sky, 'so2'].values
        if len(v) < 5:
            continue
        x = np.log10(v) if LOG_X else v
        dens, bw = kde(x, grid, bw_panel, REFLECT_AT_ZERO and not LOG_X)
        xs = 10 ** grid if LOG_X else grid
        ax.fill_between(xs, dens, color=fs.SKY_COLOR[sky], alpha=FILL_ALPHA, linewidth=0, zorder=2)
        ax.plot(xs, dens, color=fs.SKY_COLOR[sky], linewidth=LINE_WIDTH, zorder=3)
        ymax_seen = max(ymax_seen, dens.max())
        if CENTER_STAT == 'geomean':
            med = float(10 ** np.mean(np.log10(v[v > 0])))
        elif CENTER_STAT == 'mean':
            med = float(np.mean(v))
        else:
            med = float(np.median(v))
        medians[(inst, sky)] = med
        if SHOW_MEDIANS:
            ax.axvline(med, color=fs.SKY_COLOR[sky], linestyle='--', linewidth=2, zorder=4)
        lab = fs.SKY_LABEL[sky] + (f'  (n = {len(v):,})' if LEGEND_COUNTS and LEGEND_POSITION == 'inside' else '')
        handles.append(Line2D([], [], color=fs.SKY_COLOR[sky], linewidth=LINE_WIDTH, label=lab))
        print(f'{inst} {sky:6s}: n = {len(v):,}  {CENTER_STAT} = {med:.2f}  median = {np.median(v):.2f}  '
              f'mean = {v.mean():.2f}  '
              f'bandwidth = {bw:.3f}{" (log10 units)" if LOG_X else " kg/s"}')
    handles = handles[::-1]                              # Clear first in the legend
    if SHOW_MEDIANS:
        handles.append(Line2D([], [], color=fs.INK2, linestyle='--', linewidth=2, label=CENTER_NAMES[CENTER_STAT]))
    if LOG_X:
        ax.set_xscale('log')
        ax.set_xlim(*X_LIMITS_LOG)
        ax.set_xticks(X_TICKS_LOG, [f'{t:g}' for t in X_TICKS_LOG])
        ax.minorticks_off()
        ax.set_xlabel(X_LABEL.replace(')', ', log scale)'))
    else:
        ax.set_xlim(*X_LIMITS)
        ax.set_xticks(np.arange(X_LIMITS[0], X_LIMITS[1] + 0.01, TICK_STEP))
        ax.set_xlabel(X_LABEL)
    ax.set_title(inst, fontsize=PANEL_TITLE_SIZE, fontweight='bold', pad=10)
    ax.grid(axis='x', visible=False)
    if not SHOW_Y_TICKS:
        ax.set_yticks([])
    if LEGEND_POSITION == 'inside' and p == 0:
        ax.legend(handles=handles, loc=LEGEND_LOC)
    legend_handles = handles
    if LEGEND_COUNTS and LEGEND_POSITION == 'top':      # each panel shows its own scan counts
        n_cl, n_cd = int((g['sky'] == 'Clear').sum()), int((g['sky'] == 'Cloudy').sum())
        ax.text(0.97, 0.80, f'{n_cl:,} clear scans\n{n_cd:,} cloudy scans', transform=ax.transAxes,
                ha='right', va='top', fontsize=MEDIAN_LABEL_SIZE, color=fs.INK2, linespacing=1.4)

top = Y_MAX or ymax_seen * 1.2
for ax in axes:
    ax.set_ylim(0, top)

if SHOW_MEDIANS:
    for ax, inst in zip(axes, INSTRUMENTS):
        meds = {s: medians[(inst, s)] for s in ['Clear', 'Cloudy'] if (inst, s) in medians}
        order = sorted(meds, key=meds.get)
        for k, sky in enumerate(order):
            right = k == len(order) - 1
            off = (1.04 if right else 1 / 1.04) if LOG_X else (0.2 if right else -0.2)
            xpos = meds[sky] * off if LOG_X else meds[sky] + off
            ax.text(xpos, top * 0.95, MEDIAN_LABEL_FORMAT.format(meds[sky]), color=fs.SKY_COLOR[sky],
                    ha='left' if right else 'right', va='center', fontsize=MEDIAN_LABEL_SIZE,
                    fontweight='bold', bbox=dict(facecolor='white', edgecolor='none', pad=1.5), zorder=6)

axes[0].set_ylabel(Y_LABEL)
if LEGEND_POSITION == 'top':
    fig.legend(handles=legend_handles, loc='outside upper center', ncol=len(legend_handles),
               handlelength=1.6, columnspacing=1.5)
fs.finish(fig, OUTPUT_NAME + ('_byday' if GROUP_BY == 'day' else '') + ('_logx' if LOG_X else ''))

ax.set_ylim(0, top)

if SHOW_MEDIANS:
    for ax, inst in zip(axes, INSTRUMENTS):
        meds = {s: medians[(inst, s)] for s in ['Clear', 'Cloudy'] if (inst, s) in medians}
        order = sorted(meds, key=meds.get)
        for k, sky in enumerate(order):
            right = k == len(order) - 1
            off = (1.04 if right else 1 / 1.04) if LOG_X else (0.2 if right else -0.2)
            xpos = meds[sky] * off if LOG_X else meds[sky] + off
            ax.text(xpos, top * 0.95, MEDIAN_LABEL_FORMAT.format(meds[sky]), color=fs.SKY_COLOR[sky],
                    ha='left' if right else 'right', va='center', fontsize=MEDIAN_LABEL_SIZE,
                    fontweight='bold', bbox=dict(facecolor='white', edgecolor='none', pad=1.5), zorder=6)

axes[0].set_ylabel(Y_LABEL)
if LEGEND_POSITION == 'top':
    fig.legend(handles=legend_handles, loc='outside upper center', ncol=len(legend_handles),
               handlelength=1.6, columnspacing=1.5)
fs.finish(fig, OUTPUT_NAME + ('_byday' if GROUP_BY == 'day' else '') + ('_logx' if LOG_X else ''))
