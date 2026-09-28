# Solar Grid Data Pipeline

A command-line pipeline that ingests, parses, analyzes, and visualizes 30 days of data from a regional municipal solar array. It reconciles two very different data sources and answers one question: **how does ambient temperature affect solar grid performance?**

| Source | Format | Contents |
| :--- | :--- | :--- |
| Legacy weather logs | 30 raw HTML files (`days_01.html` to `days_30.html`) | Temperature, humidity, wind speed, precipitation |
| Grid performance metrics | `grid_performance.json` | Power generated (kWh), battery efficiency, curtailment events |

Everything is written in standard-library Python plus NumPy and Matplotlib. `pandas`, `BeautifulSoup`, and `scikit-learn` are **not** used, per the project rules.

---

## Requirements

- Python 3.8+
- `numpy`
- `matplotlib`

```bash
pip install numpy matplotlib
```

All other imports (`argparse`, `json`, `csv`, `re`, `pathlib`) are part of the standard library.

---

## Usage

```bash
python energy_pipeline.py [--parse] [--analyze <mode>] [--plot <style>] [--path <folder>] [-f <csvname>]
```

| Flag | Description | Default |
| :--- | :--- | :--- |
| `--parse` | Parse the HTML logs and JSON file and write a merged CSV | off |
| `--analyze <mode>` | Run a statistical analysis: `corr`, `curtailment`, or `impact` | off |
| `--plot <style>` | Generate a plot: `scatter`, `timeline`, or `histogram` | off |
| `--path <folder>` | Folder containing the HTML logs and `grid_performance.json` | `.` (current directory) |
| `-f <csvname>` | Name of the CSV file to write/read | `energy_data.csv` |

### Examples

```bash
# Phase 1: parse the raw data into a CSV
python energy_pipeline.py --parse --path ./weather_data -f energy_data.csv

# Phase 2: analysis
python energy_pipeline.py --analyze corr --path ./weather_data
python energy_pipeline.py --analyze curtailment --path ./weather_data
python energy_pipeline.py --analyze impact --path ./weather_data

# Phase 3: visualization
python energy_pipeline.py --plot scatter --path ./weather_data
python energy_pipeline.py --plot timeline --path ./weather_data
python energy_pipeline.py --plot histogram --path ./weather_data
```

---

## How It Works

### Phase 1: Ingestion & Parsing (`extract`)

1. Uses `pathlib` for every file-system operation, so there are no hardcoded paths and the script runs on Windows, Linux, and macOS unchanged.
2. Loads `grid_performance.json` into a dictionary keyed by date.
3. Loops through every `*.html` file in the target folder and uses the `re` module to pull out five fields with regular expressions:

   | Field | Pattern (simplified) |
   | :--- | :--- |
   | Date | `Report Date:\s*([\d-]+)` |
   | Temperature | `Ambient Temperature:.*?([\d.]+)` |
   | Humidity | `Relative Humidity:.*?([\d.]+\|NaN)` |
   | Wind speed | `Surface Wind Speed:.*?([\d.]+)` |
   | Precipitation | `Precipitation.*?([\d.]+)` |

4. Converts the HTML date (`YYYY-MM-DD`) to the JSON key format (`MM-DD-YYYY`) and looks up that day's `power_generated_kwh`, `battery_efficiency`, and `curtailment_event`.
5. Writes one row per day to the CSV:

   `Date, Temperature, Humidity, Wind Speed, Precipitation, Power Generation, Battery Efficiency, Grid Curtailment`

### Phase 2: Vectorization & Matrix Math (`analyze`)

The CSV is read back in, rows missing the values needed for the math are skipped, and the data is loaded into NumPy arrays.

| Mode | What it computes | NumPy tools |
| :--- | :--- | :--- |
| `corr` | 1x2 Pearson correlation matrix: Temperature vs. Power Generation and Temperature vs. Battery Efficiency | `np.vstack`, `np.corrcoef`, slice `[0, 1:]` |
| `curtailment` | Mean and standard deviation of temperature on days with a curtailment event | Boolean mask indexing, `np.mean`, `np.std` |
| `impact` | Covariance between Temperature and Power Generation | `np.cov`, element `[0, 1]` |

### Phase 3: Visualization (`plot`)

Each plot is saved as a PNG in the working directory.

| Style | Output file | Description |
| :--- | :--- | :--- |
| `histogram` | `histo_plot.png` | Distribution of daily temperatures (10 bins) |
| `scatter` | `scatter_plot.png` | Temperature (x) vs. battery efficiency (y) with a linear regression line from `np.polyfit` |
| `timeline` | `timeline_plot.png` | Dual-axis line chart: temperature (left axis) and power generated in kWh (right axis) |

### Keeping results current (`latest_date_check`)

Before any `--analyze` or `--plot` run, the script compares file modification times:

- If the CSV doesn't exist, it runs the parser automatically.
- If `grid_performance.json` or any HTML log is **newer** than the CSV, it re-parses first.
- Otherwise it reuses the existing CSV.

This guarantees the analysis and plots always reflect the latest source data without re-parsing on every run.

### "Never Crash" error handling

- Missing or unreadable directory, JSON file, or CSV: prints a warning and returns instead of raising.
- Regex misses and non-numeric values: stored as `None` and counted as validation warnings.
- Days with no matching JSON record: counted as a warning.
- Corrupted rows in the CSV: skipped during analysis and plotting.
- Analysis and plotting are wrapped in `try/except` so a bad value can't terminate the script.

---

## Sample Results

### Temperature distribution

![Temperature histogram](histo_plot.png)

The temperature data is bimodal: days cluster around 16 to 19 °C and again around 31 to 35 °C, with few days in between.

### Temperature vs. battery efficiency

![Scatter plot with regression line](scatter_plot.png)

The regression line has a slope of about **-0.0067**, meaning battery efficiency drops slightly as ambient temperature rises. The scatter is wide, so the trend is modest.

### 30-day timeline: temperature vs. power generation

![Dual-axis timeline](timeline_plot.png)

Temperature (red, left axis) and power generated (blue, right axis) are plotted on separate y-axes because their scales differ.

---

## Project Structure

```
.
├── energy_pipeline.py      # The full pipeline (parse / analyze / plot)
├── README.md
├── weather_data/           # Input: days_01.html ... days_30.html + grid_performance.json
├── energy_data.csv         # Generated by --parse
├── histo_plot.png          # Generated by --plot histogram
├── scatter_plot.png        # Generated by --plot scatter
└── timeline_plot.png       # Generated by --plot timeline
```

---

## Notes & Limitations

- The output CSV and PNG files are written to the **current working directory**, not the `--path` folder.
- The timeline plot currently graphs temperature against power generation. The other weather parameters (humidity, wind speed, precipitation) are parsed into the CSV but not plotted.
- Days missing a temperature, power, or battery value are dropped from the analysis and plots, so the plots may show fewer than 30 points.

---

## Development Notes

- Built for ECE 448 at NC State.
- Generative AI was used only as an explainer (regex syntax, NumPy indexing, debugging exceptions), not to generate blocks of code, per the course AI guidelines. See the separate AI Prompt / Debugging Log deliverable.
