# 📊 CSV Data Analyzer & Report Generator

A command-line tool that takes any CSV file and produces a clean, self-contained
HTML report — overview stats, per-column summaries, histograms, category bar
charts, and a correlation heatmap. No dashboard server, no dependencies at
report-view time: just one HTML file you can open, email, or host anywhere.

## Why this exists

Most "CSV analyzer" scripts just dump `df.describe()` to the console. This one
turns that into an actual shareable artifact — useful for quick data exploration,
portfolio demos, or as a starting point for a bigger reporting pipeline.

## Features

- **Overview panel** — row/column counts, memory usage, duplicate rows, missing values
- **Per-column summary table** — dtype, missing %, unique count, mean/median/std/min/max (numeric) or most common value (categorical)
- **Auto-generated charts**
  - Histograms for numeric columns
  - Bar charts of top categories for text columns
  - Correlation heatmap across numeric columns
- **Single-file output** — charts are embedded as base64 PNGs directly in the HTML, so the report has zero external dependencies

## Demo

```bash
python csv_analyzer.py sample_data.csv --output report.html
```

Open `report.html` in any browser.

## Installation

```bash
git clone https://github.com/<your-username>/csv-analyzer.git
cd csv-analyzer
pip install -r requirements.txt
```

## Usage

```bash
python csv_analyzer.py <path-to-csv> [--output report.html] [--top-n 10]
```

| Flag | Description | Default |
|------|-------------|---------|
| `--output`, `-o` | Output HTML file path | `report.html` |
| `--top-n` | Number of top categories shown per bar chart | `10` |

## Example

```bash
python csv_analyzer.py sample_data.csv
✅ Report generated: report.html
   Rows: 20 | Columns: 6
```

## Project structure

```
csv-analyzer/
├── csv_analyzer.py     # main script
├── sample_data.csv     # example dataset for testing
├── requirements.txt
└── README.md
```

## Possible extensions (good next commits)

- [ ] Add CLI flag to export stats as JSON/Markdown alongside HTML
- [ ] Support Excel (`.xlsx`) input via `pandas.read_excel`
- [ ] Add outlier detection (IQR method) per numeric column
- [ ] Add a `--dark-mode` flag for the report theme
- [ ] Package as a pip-installable CLI (`pip install csv-analyzer`)
- [ ] Add basic unit tests with `pytest`

## Tech stack

Python · pandas · matplotlib · argparse

## License

MIT
