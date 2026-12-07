"""Run all four figure scripts without opening windows:  python3 make_all.py"""
import os, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
env = dict(os.environ, FIG_SHOW='0', MPLBACKEND='Agg')
for script in ['fig1_wind_map.py', 'fig2_sky_switch.py', 'fig3_wind_so2_logfit.py', 'fig4_so2_vs_plume_size.py',
               'fig5_so2_distribution.py']:
    print(f'\n=== {script}')
    r = subprocess.run([sys.executable, str(here / script)], cwd=here, env=env)
    if r.returncode:
        sys.exit(f'{script} failed')
print(f'\nAll figures in {here / "figures"}')
