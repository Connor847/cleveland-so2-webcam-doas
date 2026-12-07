"""
figstyle.py - shared colours, fonts, data paths and loaders for the four
presentation figures. Change something here and it changes in every figure.

The four figure scripts import this file, so keep it in the same folder.
"""
import os
import glob
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent

# ==========================================================================
# DATA LOCATION
# ==========================================================================
# Put the two CSVs in the "data" folder next to these scripts, or set
# DATA_DIR to the folder that holds them. If DATA_DIR is None the scripts look
# in ./data, then in Google Drive for desktop (My Drive/vigia-plumenet/data_examples).
DATA_DIR = None
DOAS_FILE = 'FullTimeSeriesCleveland.csv'
IMG_FILE = 'Cleveland_Full_Plume_Analysis_expanded.csv'

OUT_DIR = HERE / 'figures'          # where PNG / PDF files are written
SAVE_FORMATS = ('png', 'pdf')       # add 'svg' if you want an editable vector
PNG_DPI = 300
SHOW = os.environ.get('FIG_SHOW', '1') == '1'   # open a window after saving

# ==========================================================================
# COLOURS - Clear / Cloudy are used identically in every figure
# ==========================================================================
CLEAR = '#1baf7a'                   # green
CLOUDY = '#6250d6'                  # violet
SKY_COLOR = {'Clear': CLEAR, 'Cloudy': CLOUDY}
SKY_LABEL = {'Clear': 'Clear', 'Cloudy': 'Cloudy'}   # wording used in legends / labels

# Background tint used for clear / cloudy periods (fig 2)
SKY_TINT_ALPHA = 0.10

# Ratio colour map (fig 1): cloudy ÷ clear < 1 -> green (clear higher),
# > 1 -> violet (cloudy higher), 1 -> neutral grey.
RATIO_COLORS = ['#0b5e40', '#1baf7a', '#a6e0c8', '#f0efec', '#c9c2f3', '#6250d6', '#35278f']
RATIO_CMAP = LinearSegmentedColormap.from_list('clear_cloudy', RATIO_COLORS)

# Instruments are told apart by line style / marker, not colour, so colour
# always means sky state. Change these if you prefer coloured instruments.
INSTRUMENT_STYLE = {
    'CLNE': dict(color='#1f1f1d', linestyle='-', marker='o'),
    'CLES': dict(color='#8a8984', linestyle='--', marker='s'),
}

# Neutral inks
INK = '#0b0b0b'          # titles, main text
INK2 = '#52514e'         # axis labels, secondary text
MUTED = '#8a8984'
GRID = '#e4e3df'
EMPTY = '#f3f2ef'        # "no data" fill

# ==========================================================================
# TYPE + SIZE
# ==========================================================================
FONT_FAMILY = ['Inter', 'Helvetica Neue', 'Helvetica', 'Arial', 'DejaVu Sans']
FONT_SIZE = 15           # base size; labels/ticks scale from this
FIGSIZE = (13.33, 7.5)   # 16:9 slide, inches


def apply_style():
    s = FONT_SIZE
    plt.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': FONT_FAMILY,
        'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white',
        'axes.edgecolor': '#b9b8b3', 'axes.labelcolor': INK, 'axes.titlecolor': INK,
        'text.color': INK, 'xtick.color': INK2, 'ytick.color': INK2,
        'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.8,
        'axes.spines.top': False, 'axes.spines.right': False, 'axes.axisbelow': True,
        'font.size': s, 'axes.labelsize': s + 2, 'axes.titlesize': s + 3,
        'xtick.labelsize': s, 'ytick.labelsize': s, 'legend.fontsize': s - 1,
        'legend.frameon': False, 'pdf.fonttype': 42, 'svg.fonttype': 'none',
    })
    import logging
    logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)


# ==========================================================================
# STUDY CONSTANTS
# ==========================================================================
SCANNERS = {'MAYP115019': 'CLNE', 'MAYP115415': 'CLES'}
BEARING = {'CLNE': 36.8, 'CLES': 92.9}        # direction from vent toward each scanner (deg)
MATCH_MIN = 30                                # scan <-> camera image matching window (min)
LOCAL_OFFSET = pd.Timedelta(hours=10)         # local day = UTC - 10 h


# ==========================================================================
# DATA LOADING
# ==========================================================================
def _find(fname):
    cands = []
    if DATA_DIR:
        cands.append(Path(DATA_DIR).expanduser() / fname)
    cands.append(HERE / 'data' / fname)
    cands.append(HERE / fname)
    for root in glob.glob(os.path.expanduser('~/Library/CloudStorage/GoogleDrive-*')):
        for sub in ('My Drive/vigia-plumenet/data_examples', 'My Drive'):
            cands.append(Path(root) / sub / fname)
    for p in cands:
        if p.exists():
            return p
    raise FileNotFoundError(
        f'Could not find {fname}. Put it in {HERE / "data"} or set DATA_DIR in figstyle.py.\n'
        'Looked in:\n  ' + '\n  '.join(str(c) for c in cands))


def load_doas(require_direction=False, positive_so2=False):
    """DOAS scans with columns t, so2 (kg/s), ws (m/s), wd (deg), inst, day."""
    d = pd.read_csv(_find(DOAS_FILE))
    d.columns = [c.strip() for c in d.columns]
    d = d.rename(columns={'SO2EmissionRate [kg/s]': 'so2', 'WindSpeed [m/s]': 'ws',
                          'WindDirection [deg]': 'wd'})
    d['t'] = pd.to_datetime(d['DateTime [UTC]'], format='%d-%b-%Y %H:%M:%S')
    d['inst'] = d['InstrumentID'].astype(str).str.strip().map(SCANNERS)
    need = ['so2', 'ws', 'inst'] + (['wd'] if require_direction else [])
    d = d.dropna(subset=need).sort_values('t')
    d = d[d['ws'] > 0]
    if positive_so2:
        d = d[d['so2'] > 0]
    d['day'] = (d['t'] - LOCAL_OFFSET).dt.strftime('%Y-%m-%d')
    return d.reset_index(drop=True)


def load_images():
    """Camera record with columns t_img, sky ('Clear'/'Cloudy'), day, plume_coverage_pct, ..."""
    img = pd.read_csv(_find(IMG_FILE))
    img['t_img'] = pd.to_datetime(img['datetime_utc'])
    img['sky'] = np.where(img['visibility'] == 'CLEAR', 'Clear', 'Cloudy')
    img['day'] = (img['t_img'] - LOCAL_OFFSET).dt.strftime('%Y-%m-%d')
    return img.sort_values('t_img').reset_index(drop=True)


def match_scans(d, img, cols=('sky',), minutes=MATCH_MIN):
    """Attach the nearest camera image (within +/- minutes) to each scan."""
    keep = ['t_img'] + [c for c in cols if c != 't_img']
    m = pd.merge_asof(d.sort_values('t'), img[keep].sort_values('t_img'), left_on='t',
                      right_on='t_img', direction='nearest',
                      tolerance=pd.Timedelta(minutes=minutes))
    return m.dropna(subset=['sky']).reset_index(drop=True)


# ==========================================================================
# SAVING
# ==========================================================================
def finish(fig, name):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for ext in SAVE_FORMATS:
        fig.savefig(OUT_DIR / f'{name}.{ext}', dpi=PNG_DPI if ext == 'png' else None,
                    bbox_inches='tight')
    print(f'saved {OUT_DIR / name}.[{",".join(SAVE_FORMATS)}]')
    if SHOW:
        plt.show()
    plt.close(fig)
