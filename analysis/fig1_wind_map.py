"""
Figure 1 - Cloudy vs clear SO2 by wind direction and speed (polar map).

Each sector is one wind cell: the direction the plume blows TOWARD (sector) and
the wind speed (ring). The colour and label give cloudy SO2 divided by clear
SO2 in that cell, so wind is held roughly constant inside each cell.
Hatched cells have fewer than MIN_PER_CELL clear or cloudy scans.

Run:  python3 fig1_wind_map.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

import figstyle as fs

# ==========================================================================
# SETTINGS - edit these
# ==========================================================================
OUTPUT_NAME = 'fig1_cloud_vs_clear_wind_map'
INSTRUMENTS = ['CLNE', 'CLES']        # one panel each, left to right

# How each cell is summarised:
#   'geomean' - ratio of geometric means (mean of log SO2); what the earlier slide used
#   'median'  - ratio of medians
CELL_STAT = 'geomean'

DIR_BIN_DEG = 45                      # sector width in degrees (45 -> 8 sectors)
SPEED_EDGES = [0, 8, 13, 60]          # ring edges in m/s
SPEED_LABELS = ['<8', '8–13', '>13 m/s']
MIN_PER_CELL = 3                      # minimum clear AND cloudy scans to colour a cell

RATIO_LIMITS = (0.4, 2.5)             # colour scale ends (cloudy ÷ clear)
RATIO_TICKS = [0.4, 0.6, 1, 1.6, 2.5]
CELL_LABEL_FONTSIZE = 20
CELL_LABEL_FORMAT = '{:.2f}×'         # e.g. '{:.1f}×' for one decimal

SHOW_SCANNER_LINE = True              # black line toward the scanner
SHOW_SCAN_COUNTS = True               # "n clear and n cloudy scans" under each panel
PANEL_TITLE_SIZE = 20
EMPTY_HATCH = '///'                   # cells with too few scans; '' for plain white
EMPTY_HATCH_COLOR = '#cfcec9'
#COLORBAR_LABEL = ("Clear Higher SO2           Geometric Mean Ratio of SO2              Cloudy Higher SO2")
FIGSIZE = fs.FIGSIZE
CMAP = fs.RATIO_CMAP                  # shared green <-> violet map from figstyle.py
fs.FONT_SIZE = 35
# ==========================================================================
fs.apply_style()

d = fs.load_doas(require_direction=True, positive_so2=True)
img = fs.load_images()
m = fs.match_scans(d, img)
m['toward'] = (m['wd'] + 180) % 360
m['dbin'] = (m['toward'] // DIR_BIN_DEG).astype(int)
m['sbin'] = pd.cut(m['ws'], SPEED_EDGES, labels=False, right=False)
m = m.dropna(subset=['sbin'])
m['sbin'] = m['sbin'].astype(int)
m['lso2'] = np.log10(m['so2'])
print(f'{len(m):,} scans matched to a camera image within {fs.MATCH_MIN} min')


def cell_table(g):
    if CELL_STAT == 'median':
        val = g.groupby(['dbin', 'sbin', 'sky'])['so2'].median().pipe(np.log10)
    else:
        val = g.groupby(['dbin', 'sbin', 'sky'])['lso2'].mean()
    n = g.groupby(['dbin', 'sbin', 'sky']).size()
    t = pd.concat({'val': val, 'n': n}, axis=1).unstack('sky').dropna()
    t = t[(t[('n', 'Clear')] >= MIN_PER_CELL) & (t[('n', 'Cloudy')] >= MIN_PER_CELL)]
    t['log_ratio'] = t[('val', 'Cloudy')] - t[('val', 'Clear')]
    return t


lo, hi = np.log10(RATIO_LIMITS)
lim = max(abs(lo), abs(hi))
norm = TwoSlopeNorm(vmin=-lim, vcenter=0, vmax=lim)
w = np.radians(DIR_BIN_DEG)
ring = [0.7 + k for k in range(len(SPEED_EDGES))]      # inner radius of each ring
fig, axes = plt.subplots(1, len(INSTRUMENTS), figsize=FIGSIZE, subplot_kw={'projection': 'polar'}, layout='constrained')
axes = np.atleast_1d(axes)
fig.subplots_adjust(left=0.03, right=0.97, top=0.88, bottom=0.22, wspace=0.25)

for ax, inst in zip(axes, INSTRUMENTS):
    g = m[m['inst'] == inst]
    t = cell_table(g)
    for (db, sb), _ in g.groupby(['dbin', 'sbin']):
        ax.bar(db * w, 1, width=w, bottom=ring[sb], align='edge', color='white',
               edgecolor=EMPTY_HATCH_COLOR, hatch=EMPTY_HATCH, linewidth=0)
        ax.bar(db * w, 1, width=w, bottom=ring[sb], align='edge', fill=False,
               edgecolor='white', linewidth=2)
    for (db, sb), r in t.iterrows():
        lr = float(r['log_ratio'].iloc[0]) if hasattr(r['log_ratio'], 'iloc') else float(r['log_ratio'])
        ax.bar(db * w, 1, width=w, bottom=ring[sb], align='edge',
               color=CMAP(norm(np.clip(lr, -lim, lim))), edgecolor='white', linewidth=2, zorder=2)
        ax.text(db * w + w / 2, ring[sb] + 0.5, CELL_LABEL_FORMAT.format(10 ** lr),
                ha='center', va='center', fontsize=CELL_LABEL_FONTSIZE, zorder=4,
                color=fs.INK if abs(lr) < 0.6 * lim else 'white')
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_ylim(0, ring[-1])
    ax.set_yticks([r + 0.5 for r in ring[:-1]], SPEED_LABELS, fontsize=11, color=fs.INK2)
    ax.set_rlabel_position(202)
    ax.set_xticks(np.radians(np.arange(0, 360, 45)), ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'],
                  fontsize=13)
    ax.grid(color=fs.GRID)
    if SHOW_SCANNER_LINE and inst in fs.BEARING:
        b = np.radians(fs.BEARING[inst])
        ax.plot([b, b], [0, ring[-1]], color=fs.INK, linewidth=2, zorder=5)
    ax.set_title(inst, fontsize=PANEL_TITLE_SIZE, pad=18, fontweight='bold')
    if SHOW_SCAN_COUNTS:
        n_cl, n_cd = int((g['sky'] == 'Clear').sum()), int((g['sky'] == 'Cloudy').sum())
        ax.text(0.5, -0.07, f'{n_cl:,} clear and {n_cd:,} cloudy scans', transform=ax.transAxes,
                ha='center', va='top', fontsize=14, color=fs.INK2)

#cax = fig.add_axes([0.30, 0.075, 0.40, 0.025])
#cb = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=CMAP), cax=cax, orientation='horizontal')
#cb.set_ticks(np.log10(RATIO_TICKS), labels=[f'{v:g}×' for v in RATIO_TICKS])
#cb.outline.set_edgecolor('#b9b8b3')
#cb.set_label(COLORBAR_LABEL, fontsize=13)

fs.finish(fig, OUTPUT_NAME)
