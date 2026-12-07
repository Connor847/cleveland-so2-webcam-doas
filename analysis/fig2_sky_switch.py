"""
Figure 2 - SO2 around the moment the camera view changes.

Left: the view turns cloudy (clear -> cloudy). Right: the view clears
(cloudy -> clear). A "switch" is two consecutive camera images on the same
local day, no more than MAX_GAP_MIN apart, with different sky labels; time 0 is
halfway between them. Every scan within WINDOW_MIN of a switch is expressed
relative to that day's median SO2, averaged (in log space) in BIN_MIN bins,
and stacked over all switches. Shaded bands are 95 % bootstrap intervals,
resampling whole days.

Run:  python3 fig2_sky_switch.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle as fs

# ==========================================================================
# SETTINGS - edit these
# ==========================================================================
OUTPUT_NAME = 'fig2_sky_switch_response'
INSTRUMENTS = ['CLNE', 'CLES']

WINDOW_MIN = 150          # minutes shown either side of the switch
BIN_MIN = 30              # averaging bin width (minutes)
MAX_GAP_MIN = 75          # max gap between the two images that define a switch
N_BOOT = 1000             # bootstrap resamples (lower = faster, e.g. 200 while adjusting)
SHOW_CI = True            # shaded 95 % interval
CI_ALPHA = 0.14
SEED = 0

Y_LIMITS = (0.6, 1.55)
Y_TICK_FORMAT = '{:.1f}×'
Y_LABEL = 'SO₂ relative to that day’s median'
X_LABEL = 'Minutes from sky change'
X_TICKS = [-120, -60, 0, 60, 120]
PANEL_TITLES = {'arrives': 'Camera view turns cloudy', 'clears': 'Camera view clears'}
SHOW_SKY_WORDS = True     # "clear" / "cloudy" written in each half
SKY_WORD_Y = 1.47         # height of those words (data units)
LEGEND_COUNTS = False     # add "(n switches, n days)" to the legend
LEGEND_PANEL = 0          # which panel holds the legend (0, 1, or None for both)
LEGEND_LOC = 'lower center'
LINE_WIDTH = 3
MARKER_SIZE = 7
FIGSIZE = (13.33, 6.8)
fs.FONT_SIZE = 28

# ==========================================================================
fs.apply_style()
rng = np.random.default_rng(SEED)

d = fs.load_doas(require_direction=True, positive_so2=True)
img = fs.load_images()

# ---- find switches
sw = []
for day, g in img.groupby('day'):
    g = g.reset_index(drop=True)
    for i in range(1, len(g)):
        if g.sky[i] != g.sky[i - 1] and (g.t_img[i] - g.t_img[i - 1]) <= pd.Timedelta(minutes=MAX_GAP_MIN):
            sw.append(dict(day=day, tm=g.t_img[i - 1] + (g.t_img[i] - g.t_img[i - 1]) / 2,
                           kind='arrives' if g.sky[i] == 'Cloudy' else 'clears'))
sw = pd.DataFrame(sw)
print(f'{len(sw)} switches: {sw.kind.value_counts().to_dict()}')

bins = np.arange(-WINDOW_MIN, WINDOW_MIN + 1, BIN_MIN)
cent = (bins[:-1] + bins[1:]) / 2

res = {}
for inst in INSTRUMENTS:
    s = d[d['inst'] == inst].copy()
    s['lrel'] = np.log10(s['so2'] / s.groupby('day')['so2'].transform('median'))
    by_day = {k: v for k, v in s.groupby('day')}
    rows = []
    for e, r in enumerate(sw.itertuples()):
        x = by_day.get(r.day)
        if x is None:
            continue
        off = (x['t'] - r.tm).dt.total_seconds() / 60
        x = x[off.abs() <= WINDOW_MIN]
        for o, v in zip(off[off.abs() <= WINDOW_MIN], x['lrel']):
            rows.append((e, r.day, r.kind, o, v))
    ev = pd.DataFrame(rows, columns=['e', 'day', 'kind', 'off', 'lrel'])
    ev['bin'] = pd.cut(ev['off'], bins, labels=cent, include_lowest=True).astype(float)
    per = ev.groupby(['kind', 'e', 'day', 'bin'])['lrel'].mean().reset_index()
    for kind, k in per.groupby('kind'):
        mean = k.groupby('bin')['lrel'].mean().reindex(cent).values
        lo = hi = None
        if SHOW_CI and N_BOOT > 0:
            days = k['day'].unique()
            # day x bin table of (sum, count) so each resample is a fast weighted sum
            sums = k.pivot_table(index='day', columns='bin', values='lrel', aggfunc='sum').reindex(columns=cent)
            cnts = k.pivot_table(index='day', columns='bin', values='lrel', aggfunc='count').reindex(columns=cent)
            S, C = sums.fillna(0).values, cnts.fillna(0).values
            boots = []
            for _ in range(N_BOOT):
                idx = rng.integers(0, len(days), len(days))
                with np.errstate(invalid='ignore', divide='ignore'):
                    boots.append(S[idx].sum(0) / C[idx].sum(0))
            lo, hi = np.nanpercentile(np.array(boots), [2.5, 97.5], axis=0)
            lo, hi = 10 ** lo, 10 ** hi
        res[(inst, kind)] = dict(mean=10 ** mean, lo=lo, hi=hi, n_ev=k['e'].nunique(), n_days=k['day'].nunique())

# ---- plot
fig, axes = plt.subplots(1, 2, figsize=FIGSIZE, sharey=True, layout='constrained')
panels = [('arrives', 'Clear', 'Cloudy'), ('clears', 'Cloudy', 'Clear')]
for p, (ax, (kind, before, after)) in enumerate(zip(axes, panels)):
    ax.axvspan(-WINDOW_MIN, 0, color=fs.SKY_COLOR[before], alpha=fs.SKY_TINT_ALPHA, linewidth=0)
    ax.axvspan(0, WINDOW_MIN, color=fs.SKY_COLOR[after], alpha=fs.SKY_TINT_ALPHA, linewidth=0)
    if SHOW_SKY_WORDS:
        for xc, sky in [(-WINDOW_MIN / 2, before), (WINDOW_MIN / 2, after)]:
            ax.text(xc, SKY_WORD_Y, fs.SKY_LABEL[sky].lower(), ha='center', fontsize=fs.FONT_SIZE,
                    color=fs.SKY_COLOR[sky], fontweight='bold')
    ax.axvline(0, color=fs.INK2, linewidth=1.5)
    ax.axhline(1, color=fs.INK2, linestyle=':', linewidth=1.2)
    handles = []
    for inst in INSTRUMENTS:
        r = res.get((inst, kind))
        if r is None:
            continue
        st = fs.INSTRUMENT_STYLE.get(inst, dict(color=fs.INK, linestyle='-', marker='o'))
        if SHOW_CI and r['lo'] is not None:
            ax.fill_between(cent, r['lo'], r['hi'], color=st['color'], alpha=CI_ALPHA, linewidth=0)
        ax.plot(cent, r['mean'], color=st['color'], linestyle=st['linestyle'], linewidth=LINE_WIDTH,
                marker=st['marker'], markersize=MARKER_SIZE, markeredgecolor='white', zorder=3)
        lab = inst + (f'  ({r["n_ev"]} switches, {r["n_days"]} days)' if LEGEND_COUNTS else '')
        handles.append(Line2D([], [], color=st['color'], linestyle=st['linestyle'], linewidth=LINE_WIDTH,
                              marker=st['marker'], markersize=MARKER_SIZE, markeredgecolor='white', label=lab))
    ax.set_xlim(-WINDOW_MIN, WINDOW_MIN)
    ax.set_xticks(X_TICKS)
    ax.set_title(PANEL_TITLES[kind], pad=10)
    if LEGEND_PANEL is None or LEGEND_PANEL == p:
        ax.legend(handles=handles, loc=LEGEND_LOC, handlelength=3)

axes[0].set_ylim(*Y_LIMITS)
axes[0].set_ylabel(Y_LABEL)
axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: Y_TICK_FORMAT.format(v)))
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.supxlabel(X_LABEL, fontsize=fs.FONT_SIZE + 2, y=0.02)

for (inst, kind), r in res.items():
    print(f'{inst} {kind}: {r["n_ev"]} switches on {r["n_days"]} days')
fs.finish(fig, OUTPUT_NAME)
