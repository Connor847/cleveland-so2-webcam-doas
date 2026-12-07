# What Webcams Can Tell Us About Volcanic Plumes and SO₂ at Alaska's Cleveland Volcano

**Connor Feldman, Einat Lev, Christoph Kern, Skye Kushner, Terry Plank**
AVERT · Lamont-Doherty Earth Observatory, Columbia University · U.S. Geological Survey · University of Alaska Anchorage
*Presented at the AGU Fall Meeting 2026*

Pairing a volcano webcam with an image-segmenting model, we tested how weather, wind and the visible plume relate to SO₂ measurements at Cleveland Volcano. Clouds over the vent cause no detectable jump in SO₂ readings within a day, low wind speeds lead to likely underestimates, and the size of the visible plume tells you almost nothing about how much SO₂ is coming out.

This repository contains the write-up, the analysis and figure code, the data tables behind every figure, and the fine-tuned segmentation model weights.

![AVERT CLNE super-site on the northeast flank of Cleveland Volcano](docs/figures/clne-station.jpg)
*The CLNE station on Cleveland's northeast flank.*

## Contents

- [Key findings](#key-findings)
- [Background](#background)
- [Method](#method)
- [Results](#results)
- [Caveats](#caveats)
- [What's next](#whats-next)
- [Repository layout](#repository-layout)
- [Reproducing the figures](#reproducing-the-figures)
- [Model weights](#model-weights)
- [Data](#data)
- [Citation](#citation)
- [Acknowledgements](#acknowledgements)
- [References](#references)

## Key findings

- **Low clouds over the vent don't cause a sudden shift in measured SO₂.** Cloudy-period emission rates run about 20–25% higher overall, which fits a known effect where clouds smear the plume across the scan. Cloudy-day data are still usable, but the difference is worth tracking.
- **Low wind speeds likely lead to underestimates.** Emission rates climb with wind speed and level off around 10 m/s, most likely because poorly defined plumes and plume-height assumptions matter more in light wind.
- **Visible plume size is not a proxy for SO₂** (R² = 0.002). Webcams add real value by putting DOAS data in context (visibility, plume direction, weather), but they can't replace a gas instrument.

## Background

Sulfur dioxide (SO₂) is one of the most useful gases a volcano gives off. SO₂ output scales with the volume of magma involved, so a rise or fall in SO₂ can signal a change in magma conditions beneath the surface. It is also safer and easier to measure than many other indicators.

At open-vent volcanoes, which degas continuously, SO₂ is commonly measured with a scanning DOAS instrument (Differential Optical Absorption Spectroscopy). The scanner sweeps across the sky downwind of the vent and measures how much SO₂ sunlight passes through in each direction. Adding those column measurements across the plume gives the amount of SO₂ in one cross section; multiplying by the plume's speed, taken from a weather model, gives an emission rate in kilograms per second.

This work is part of AVERT (Anticipating Volcanic Eruptions in Real Time), a Gordon and Betty Moore Foundation-funded collaboration led by Lamont-Doherty Earth Observatory. AVERT runs multi-parameter monitoring networks on four volcanoes (Cleveland, Okmok, Poás and Villarrica) and makes the data openly available in real time.

Mount Cleveland sits in the Islands of Four Mountains in Alaska's Aleutian chain. It is an open-vent volcano that degasses continuously and rarely shows ground deformation. AVERT installed its network in fall 2022, including a "super-site" on the northeast flank (station CLNE) with a seismometer, GNSS station, DOAS scanner, and visible and thermal cameras. A second DOAS scanner sits at station CLES on the east side.

The Aleutians are cloudy much of the time, which raised two questions:

1. **Do low clouds affect DOAS SO₂ emission rates?**
2. **Does the size of the visible plume track the SO₂ the DOAS measures?** If it did, a webcam could stand in for gas measurements at volcanoes that have a camera but no DOAS.

## Method

**Data.** SO₂ emission rates and wind come from the 2026 USGS data release by Kern et al. (NOVAC scanning DOAS at CLNE and CLES, with wind speed and direction from the ERA5 reanalysis). Imagery comes from the visible-light camera at CLNE, one photo per hour during daylight. Each DOAS scan is matched to the nearest webcam image.

**Segmentation.** We fine-tuned [VIGIA-PlumeNet](#references) (Giffard-Roisin et al., *Volcanica*), a DINOv2-based model that labels every pixel of a volcano image as land, eruption column, ash emission, non-ash emission, lava, or background/sky, on Cleveland imagery. The segmentation gives two things per image:

- **Edifice visibility.** The summit outline traced on a clear day is compared with what the model can still see. Each scan is labeled clear or cloudy depending on whether the summit is visible or hidden.
- **Plume size and direction.** Plume area as a share of the image, and the direction of a line from the vent to the plume centroid.

| Cloud classification | Plume mask |
|---|---|
| ![Cloudy webcam image with the clear-day summit outline overlaid](docs/figures/cloud-classification.jpg) | ![Plume segmentation mask with vent, centroid and plume axis](docs/figures/plume-mask.jpg) |
| Dashed line: summit on a clear day. Purple line: what the model can still see. | Line from the vent to the plume centroid gives its direction. |

## Results

### 1. Cloudy scans show higher emission rates, but no jump when the sky changes

Across the full record, cloudy scans had higher emission rates at both scanners. Geometric means were 3.3 vs 2.6 kg/s at CLNE and 3.8 vs 3.2 kg/s at CLES, roughly 20–25% higher under cloud. Cloudy scans also far outnumbered clear ones (4,927 vs 1,623 at CLNE; 2,583 vs 458 at CLES).

![Density distributions of SO2 emission rate for clear and cloudy scans at CLNE and CLES](docs/figures/so2-clear-vs-cloudy.png)
*Distribution of SO₂ emission rates for clear (green) and cloudy (purple) scans. Dashed lines mark geometric means.*

Wind was a likely confounder, so we split the scans into eight wind-direction sectors and three wind-speed bands and computed the cloudy-to-clear ratio in each bin. Cloudy scans still read higher in most bins, including those pointing toward each scanner.

![Polar plots of cloudy-to-clear SO2 ratio by wind direction and speed](docs/figures/wind-direction-ratio.png)
*Cloudy-to-clear emission-rate ratio by modeled wind direction (sectors) and wind speed (rings). Purple: cloudy higher; green: clear higher. West and southwest bins are probably wind-model errors (see [Caveats](#caveats)).*

Within individual days, we normalized SO₂ to that day's median and tracked it for two hours either side of each change in sky conditions. If clouds directly raised the readings, SO₂ should step up when the view turned cloudy and step down when it cleared. The data are noisy, but there is no sustained shift either way. Clouds do not cause a large, immediate change in measured SO₂, though a smaller effect is hard to rule out with data this noisy.

![SO2 relative to daily median around sky-condition changes](docs/figures/sky-change.png)
*SO₂ relative to the day's median, two hours before and after the sky changed.*

**Why might cloudy scans still read higher?** Low clouds scatter light into the scanner's line of sight that never passed through the plume. This *light dilution* lowers the measured SO₂ columns. But an emission rate depends on the total SO₂ summed across the plume cross section, not on the peak. Simulations by Kushner et al. (2025) show that as low clouds thicken, the plume appears increasingly wide while its peak columns drop. A wider, flatter plume can add up to more total SO₂ even though no single measurement is higher, which would raise cloudy-day emission rates overall. (Thanks to Christoph Kern for pointing to this mechanism.)

### 2. Low wind speeds likely lead to underestimates

In an ideal measurement, the emission rate would not depend on wind speed: stronger wind spreads the same SO₂ over a longer stretch of plume, and multiplying by wind speed cancels that out. At Cleveland it does depend on wind speed. Emission rates rise roughly logarithmically and level off around 10 m/s. The fit across individual scans is loose (R² of 0.15 for clear and 0.11 for cloudy), but the median emission rate in each 2 m/s band climbs steadily below 10 m/s.

![SO2 emission rate versus wind speed with logarithmic fits](docs/figures/so2-vs-wind-speed.png)
*SO₂ emission rate vs. wind speed (CLNE). Diamonds are medians per 2 m/s band; the orange line is a fit through the medians from 0 to 10 m/s.*

Two likely reasons:

- **The plume isn't well defined.** In light wind the plume drifts rather than streams, so a scan may not capture the whole cross section.
- **Plume height assumptions.** The emission rate calculation depends on the plume's height, or its distance from the scanner (equation 28 in Kern, 2025). Light wind tends to let plumes rise; strong wind pushes them down to hug the ground. The USGS data release corrects for this with an empirical relationship developed for Cleveland by Skye Kushner, but no correction is perfect.

### 3. Plume size is not a proxy for SO₂

Linear and quadratic fits between plume size (as a share of the image) and SO₂ emission rate both gave R² = 0.002. The visible plume is mostly condensed water vapor, and how big it looks depends heavily on humidity and temperature, not just on what the volcano is releasing.

![SO2 emission rate versus visible plume size](docs/figures/plume-size-vs-so2.png)
*SO₂ emission rate vs. plume size as a share of the image.*

## Caveats

- **Modeled wind is not measured wind.** Wind comes from ERA5, a global reanalysis, which is sometimes wrong. Scans where the modeled plume blows west or southwest, away from both scanners, most likely reflect wind-model errors and shouldn't be trusted.
- **Measurement geometry varies.** This analysis used every scan in the data release, including ones with less favorable plume-scanner geometry.
- **One volcano, daylight only.** The visible camera only works in daylight, and everything here comes from a single site. Plume size in the image also depends on viewing angle and whether the plume is blowing toward or away from the camera.

## What's next

Repeat the analysis on only the highest-quality DOAS scans: a filtered subset that drops scans where the modeled wind direction doesn't match the detected plume position, and screens on how close the plume center is to directly overhead the scanner. That should remove much of the noise from uncertain measurement geometry and show whether the cloud and wind effects hold up.

## Repository layout

```
.
├── README.md
├── analysis/
│   ├── figstyle.py               # shared colours, fonts, data loading, scan/image matching
│   ├── fig1_wind_map.py          # cloudy ÷ clear SO₂ by wind direction and speed (polar)
│   ├── fig2_sky_switch.py        # SO₂ around the moment the view turns cloudy / clears
│   ├── fig3_wind_so2_logfit.py   # SO₂ vs wind speed with logarithmic fits
│   ├── fig4_so2_vs_plume_size.py # SO₂ vs visible plume size
│   ├── fig5_so2_distribution.py  # SO₂ distributions, clear vs cloudy
│   ├── make_all.py               # runs every figure script
│   ├── requirements.txt
│   └── data/
│       ├── FullTimeSeriesCleveland.csv
│       └── Cleveland_Full_Plume_Analysis_expanded.csv
├── model/
│   └── README.md                 # how to download and run the fine-tuned weights
└── docs/figures/                 # figures used in this README
```

## Reproducing the figures

Requires Python 3.10+.

```bash
git clone https://github.com/Connor847/cleveland-so2-webcam-doas.git
cd cleveland-so2-webcam-doas/analysis
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python3 fig3_wind_so2_logfit.py   # one figure; saves PNG + PDF to analysis/figures/ and opens a window
python3 make_all.py               # every figure, no windows
```

Each script starts with a `SETTINGS` block (instrument, months, bin sizes, fit options, axis limits). Colours and fonts shared by all figures are in `figstyle.py`. `fig2_sky_switch.py` bootstraps confidence bands; set `N_BOOT = 200` while experimenting for speed.

Scans are matched to the nearest webcam image within ±30 minutes (`MATCH_MIN` in `figstyle.py`).

## Model weights

The fine-tuned weights (`VIGIAPlumeNet_cleveland_finetuned.pth`, 89 MB) are attached to the [latest release](https://github.com/Connor847/cleveland-so2-webcam-doas/releases/latest). They are a PyTorch `state_dict` for the `DINO2SEG_small_reg` architecture (DINOv2 ViT-S/14 with registers, 6 classes) from the original [VIGIA-PlumeNet code](https://gricad-gitlab.univ-grenoble-alpes.fr/giffards/vigia-plumenet). See [`model/README.md`](model/README.md) for how to run them.

<!-- TODO: add model performance, e.g. per-class IoU / accuracy on a held-out set of labeled Cleveland images,
     and how accurate the clear/cloudy labels are against hand-checked images. -->

## Data

| File | What it is | Rows |
|---|---|---|
| `analysis/data/FullTimeSeriesCleveland.csv` | NOVAC scanning DOAS results for CLNE (`MAYP115019`) and CLES (`MAYP115415`): SO₂ emission rate, plume completeness, ERA5 wind speed and direction, plume height and position, quality flag | 16,137 scans |
| `analysis/data/Cleveland_Full_Plume_Analysis_expanded.csv` | One row per CLNE webcam image, from the fine-tuned model: summit visibility (`CLEAR` / `OCCLUDED`), `mountain_coverage`, plume coverage (% of image), plume pixels, plume direction (`angle_centroid_deg`, `angle_pca_deg`), and whether enough plume was visible to measure (`sufficient_plume`) | 3,602 images |

- The DOAS table comes from the USGS data release by Kern et al. (2026), [doi:10.5066/P13A7PE2](https://doi.org/10.5066/P13A7PE2). U.S. Government works are in the public domain; please cite the data release if you use it.
- The image table was produced for this study by running the fine-tuned model on AVERT CLNE camera images. <!-- TODO: state the license / access terms for the AVERT images and confirm column meanings. -->

## Citation

If you use this code or the fine-tuned model, please cite:

```
Feldman, C., Lev, E., Kern, C., Kushner, S., and Plank, T. (2026). Combining Visible Imagery and
Scanning DOAS to Assess Data Quality and Plume Behavior at Cleveland Volcano, Alaska.
AGU Fall Meeting 2026.
```

<!-- TODO: add the AGU abstract ID / session once available. -->

## Acknowledgements

This work was done with Einat Lev and Terry Plank (Lamont-Doherty Earth Observatory), Christoph Kern (U.S. Geological Survey) and Skye Kushner (University of Alaska Anchorage). Thanks to the AVERT team, to Dr. Kern, Dr. Kushner and Dr. Plank for their expertise and advice, and especially to Dr. Lev for advising me. AVERT is funded by the Gordon and Betty Moore Foundation.

## References

- Giffard-Roisin, S., et al. (2026). VIGIA-PlumeNet. *Volcanica*, 9(1), 259–268. CC BY 4.0.
- Hersbach, H., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146, 1999–2049.
- Kern, C. (2025). *Journal of Volcanology and Geothermal Research*, 468, 108423.
- Kern, C., Kushner, D.S., Lerner, A., Lopez, T.M., Boyce, E.S., Kaufman, M., Parker, T.J., and Brewster, I. (2026). NOVAC scanning DOAS spectral data and derived sulfur dioxide emission rates for Mount Cleveland, Alaska. U.S. Geological Survey data release. [doi:10.5066/P13A7PE2](https://doi.org/10.5066/P13A7PE2)
- Kushner, D.S., Lopez, T., Kern, C., Arellano, S., Pérez, N.M., and Barrancos, J. (2025). The ghost plume phenomenon and its impact on zenith-facing remote sensing measurements of volcanic SO₂ emission rates. *Journal of Volcanology and Geothermal Research*, 457, 108217. [doi:10.1016/j.jvolgeores.2024.108217](https://doi.org/10.1016/j.jvolgeores.2024.108217)
- Kushner, D.S. (2023). PhD dissertation, University of Alaska Fairbanks. [ScholarWorks](https://scholarworks.alaska.edu/uaf_grad_geosci/311)
- Wallace, P.J. (2001). *Journal of Volcanology and Geothermal Research*, 108, 85–106.
