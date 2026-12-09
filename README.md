# PM2.5 near Holly Ridge, Louisiana: data and method

This repository reproduces the figures in my review of the Gulf States Newsroom story of Nov. 23, 2026, "Early data show the air around Meta's Louisiana data center is above EPA limits."

## What is here

| File | Contents |
|---|---|
| `reproduce.py` | One script, standard-library Python, that computes every figure |
| `results.txt` | The script's output from the snapshot in `data/` |
| `data/airbeam_story_monitor.csv` | Minute readings from the monitor the story reports on |
| `data/airbeam_unit_<session ID>.csv` | Minute readings from the three other Holly Ridge units |
| `data/official_sites.csv` | Every AirNow PM2.5 site within 205 miles of Holly Ridge, with coordinates |
| `data/official_hourly.csv` | Hourly PM2.5 from each of those sites that reported any |
| `charts/` | Six charts and the script that draws them (`make_charts.py`, needs matplotlib) |

Run `python3 reproduce.py` to compute from the snapshot. Add `--download` to pull the four AirBeam records again from AirCasting first (about a minute). Add `--download-official` to pull the official data again from AirNow (about 3,370 files of roughly 0.7 MB each, so it is slow).

## Where the data comes from

The snapshot was downloaded on Dec. 8, 2026, and covers July 21 through Dec. 7, 2026. It replaces an earlier snapshot, downloaded on Nov. 30 and covering through Nov. 29, which is in this repository's history. No official hourly value in the earlier snapshot had changed when the data was downloaded again.

**AirBeam monitors.** The four AirBeam Mini sessions are public on AirCasting (aircasting.org), the platform the monitors upload to, under the username "Drew Hawkins":

| Unit | Session ID | PM2.5 stream ID | First reading | Last reading in snapshot |
|---|---|---|---|---|
| The unit in the story | 1969544 | 2913029 | July 22, 1:26 pm | Dec. 7 |
| Second unit | 1969379 | 2912716 | July 21, 6:40 pm | Dec. 7 |
| Third unit | 1969363 | 2912648 | July 21, 3:13 pm | Dec. 7 |
| Fourth unit | 1969351 | 2912600 | July 21, 1:22 pm | Sept. 24 |

The unit in the story is called the story's monitor below. The other three units are identified by session ID only.

Any stream can be downloaded directly:

`https://aircasting.org/api/v3/fixed_measurements?stream_id=<ID>&start_time=<ms>&end_time=<ms>`

**Official monitors.** Hourly values come from AirNow's own hourly files, not from a republished copy:

`https://files.airnowtech.org/airnow/<year>/<yyyymmdd>/HourlyData_<yyyymmddhh>.dat`

The site list and coordinates come from AirNow's site file, `https://files.airnowtech.org/airnow/today/monitoring_site_locations.dat`.

## How the official monitors were chosen

By distance, with no other selection. The script takes every site in AirNow's site file that lists PM2.5 and lies within a set distance of Holly Ridge (32.55, -91.66), and keeps each one that reported at least 75% of the hours in the comparison period.

- Twenty-eight sites lie within 205 miles. Five reported no hourly PM2.5 in the period: El Dorado, Port Allen and Madisonville, which AirNow lists as active, and Alexandria and Gaston, which it lists as inactive.
- One, City Park in New Orleans, reported 14% of hours and is excluded by the coverage rule.
- That leaves 22 monitors within 205 miles, 20 within 200 miles and 7 within 150 miles. Monroe, 23 miles away, is the nearest.

The headline comparison uses the seven monitors within 150 miles. `results.txt` also gives the result within 100, 125, 175, 200 and 205 miles, for the ten nearest, without Monroe, and for the period ending Nov. 23, so the effect of the cutoff is visible. Across those choices the group mean runs from 8.6 to 9.5 against 9.1 at the story's monitor. Two things move it most:

- **Shreveport Airport** averaged 11.1 and has no hours posted after Nov. 20, and Karnack has none after Nov. 26. The five monitors within 150 miles that were still reporting at the end of the period average 8.8, against 9.0 for all seven.
- **Monitors farther south and east**, toward the Gulf, read lower. Including them (200 miles) lowers the mean to 8.6.

An earlier draft of this comparison used ten monitors drawn from the subset of AirNow sites that AirCasting republishes. That set was not chosen by a stated rule and left out sites that AirCasting does not carry, so it has been replaced with the distance rule above.

## Definitions

- **Units.** All values are PM2.5 in micrograms per cubic meter.
- **Time.** AirBeam timestamps are local clock time (US Central), as AirCasting publishes them. Official-monitor timestamps are the UTC beginning of each hour, as AirNow publishes them.
- **Comparison period.** July 22, 2026, when the story's monitor began reporting, through Dec. 7, 2026, the last complete day in the snapshot. Official monitors are averaged over the 3,324 clock hours from the one beginning 1 pm Central on July 22, which contains that monitor's first reading, through the one beginning 11 pm on Dec. 7.
- **At publication.** The story's page shows 5:17 pm Central on Nov. 23. Figures are given through the end of that day and, for the average, through 5:17 pm.
- **Average.** The mean of all readings in the period, unless stated otherwise.
- **Hourly average.** The mean of a monitor's readings within each clock hour, using every hour that has at least one reading.
- **Daily average.** The mean of a monitor's readings within each calendar day.
- **Group mean.** The mean of the monitors' individual period averages, each monitor counted once. Each monitor is averaged over the hours it reported.
- **Running average.** The mean of all readings from the story's monitor from the first reading up to a given moment.
- **Matching periods.** Section 9 of `results.txt` looks for periods that reproduce the story's three figures, using only readings available at publication (through 5:17 pm Nov. 23). It tests every period of whole calendar days, and every period that starts and ends on a clock hour, that contains the story's highest reading (252, at 9:30 pm Aug. 26). A period matches if its average of all readings rounds to 11.8 and its share of hourly averages at or above 9 rounds to 68%. No whole-day period matches all three; the closest is Aug. 12 through Aug. 29 (11.84 and 68.52%). Every clock-hour period that matches starts between Aug. 11 and Aug. 26, ends between Aug. 28 and Sept. 1, and is at most 20 days long.
- **Flat runs.** The share of a unit's readings that fall inside a run of 120 or more consecutive identical values. AirBeam readings are whole numbers, so long runs at one value are expected when levels are low; they are not by themselves a sign of a fault.
- **Daily correlation.** The correlation between two units' daily averages, using days on which both reported at least half the day.
- **Hours when both reported.** For the story's monitor and Monroe, the clock hours in which the story's monitor has at least one reading and AirNow has a Monroe value; each monitor's hourly values are averaged over those hours only.
- **Since publication.** Nov. 24, the first full day after the story ran, through Dec. 7.
- **Share of hours at or above 9.** For the story's monitor, hourly averages of its minute readings; for Monroe, AirNow's hourly values.

## Things to know about the data

- **Repeated hour.** Clocks went back on Nov. 1, so 1:00 to 1:59 am occurred twice. AirCasting returns both sets of readings for the AirBeam units, and both are kept. Dropping one set changes the averages for the story's monitor by less than 0.01.
- **Monitors that stop early.** Shreveport Airport has no hours after Nov. 20, and Karnack and Texarkana New Boston have none after Nov. 26. November was the cleanest month, so a monitor missing late-November hours reads slightly higher than it otherwise would. All three still meet the 75% coverage rule.
- **Negative values.** AirNow publishes small negative hourly values from some instruments when concentrations are near zero. They are kept as published.
- **Outage.** The story's monitor has almost no readings from Sept. 11 to Sept. 24. Averaging the official monitors only over the hours when the story's monitor reported gives 9.1 for Monroe and 9.0 for the seven within 150 miles, against 9.1 at the story's monitor. Over the 2,899 hours when both the story's monitor and Monroe reported, the hourly averages are 9.05 and 9.07.
- **The gap with Monroe changes over time.** By calendar month the story's monitor read below Monroe in July and August (11.4 against 13.0, and 11.1 against 11.7), level with it in September and October, and above it in November (6.4 against 6.1) and the first week of December (9.6 against 7.8). From Nov. 24 through Dec. 7 it averaged 7.6 against Monroe's 6.3 and was higher on 10 of 14 days. This data cannot say whether that reflects the season, the sensor or a local source.
- **The four units disagree.** The three other units average 3.0 to 3.8 against 9.1 at the story's monitor, while tracking its day-to-day movements. The units are at different homes, so the gap could reflect real differences between locations, differences between sensors, or both. This data cannot say which.
- **Preliminary official data.** AirNow values are real-time data that agencies may later revise.
- **Different instruments and settings.** The official monitors are regulatory-grade instruments, many of them in or near towns and cities. The AirBeam units are low-cost optical sensors at rural homes. Nothing here establishes the AirBeam units' accuracy against a reference monitor, and optical sensors of this kind respond weakly to coarse dust.

## Standards cited

EPA's primary PM2.5 standards are 9.0 for the annual mean, averaged over three years, and 35 for the 24-hour average, taken at the 98th percentile and averaged over three years: https://www.epa.gov/criteria-air-pollutants/naaqs-table
