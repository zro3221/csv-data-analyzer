#!/usr/bin/env python3
"""
CSV Data Analyzer & Report Generator
-------------------------------------
Reads any CSV file, computes summary statistics, generates charts,
and produces a single self-contained HTML report.

Usage:
    python csv_analyzer.py data.csv
    python csv_analyzer.py data.csv --output my_report.html
    python csv_analyzer.py data.csv --top-n 15
"""

import argparse
import base64
import io
import sys
from datetime import datetime

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")  # no GUI backend needed
import matplotlib.pyplot as plt


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_csv(path: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(path)
    except Exception as e:
        print(f"Error reading CSV: {e}", file=sys.stderr)
        sys.exit(1)

    if df.empty:
        print("The CSV file is empty.", file=sys.stderr)
        sys.exit(1)

    return df


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

def basic_overview(df: pd.DataFrame) -> dict:
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "memory_kb": round(df.memory_usage(deep=True).sum() / 1024, 2),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_total": int(df.isna().sum().sum()),
    }


def column_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Per-column summary: dtype, missing %, unique count, and type-specific stats."""
    rows = []
    for col in df.columns:
        s = df[col]
        missing_pct = round(s.isna().mean() * 100, 2)
        row = {
            "column": col,
            "dtype": str(s.dtype),
            "missing_%": missing_pct,
            "unique": s.nunique(),
        }
        if pd.api.types.is_numeric_dtype(s):
            row.update({
                "mean": round(s.mean(), 3) if s.notna().any() else None,
                "std": round(s.std(), 3) if s.notna().any() else None,
                "min": s.min(),
                "max": s.max(),
                "median": s.median(),
            })
        else:
            top = s.mode().iloc[0] if not s.mode().empty else None
            row.update({"mean": None, "std": None, "min": None, "max": None,
                        "median": None, "most_common": top})
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Charts (rendered to base64 PNG so the report is a single portable file)
# ---------------------------------------------------------------------------

def fig_to_base64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight", dpi=110)
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def make_histograms(df: pd.DataFrame, max_cols: int = 6) -> list:
    numeric_cols = df.select_dtypes(include=np.number).columns[:max_cols]
    charts = []
    for col in numeric_cols:
        fig, ax = plt.subplots(figsize=(5, 3.2))
        df[col].dropna().plot(kind="hist", bins=25, ax=ax, color="#4C72B0", edgecolor="white")
        ax.set_title(f"Distribution of {col}")
        ax.set_xlabel(col)
        charts.append((f"Histogram: {col}", fig_to_base64(fig)))
    return charts


def make_bar_charts(df: pd.DataFrame, top_n: int = 10, max_cols: int = 4) -> list:
    cat_cols = df.select_dtypes(include=["object", "category", "string"]).columns[:max_cols]
    charts = []
    for col in cat_cols:
        counts = df[col].value_counts().head(top_n)
        if counts.empty:
            continue
        fig, ax = plt.subplots(figsize=(5, 3.2))
        counts.plot(kind="bar", ax=ax, color="#DD8452")
        ax.set_title(f"Top values: {col}")
        ax.set_ylabel("Count")
        plt.xticks(rotation=45, ha="right")
        charts.append((f"Top {top_n} values: {col}", fig_to_base64(fig)))
    return charts


def make_correlation_heatmap(df: pd.DataFrame):
    numeric_df = df.select_dtypes(include=np.number)
    if numeric_df.shape[1] < 2:
        return None
    corr = numeric_df.corr()
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    im = ax.imshow(corr, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr.columns)))
    ax.set_yticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=45, ha="right")
    ax.set_yticklabels(corr.columns)
    for i in range(len(corr.columns)):
        for j in range(len(corr.columns)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title("Correlation Matrix")
    return ("Correlation Matrix", fig_to_base64(fig))


# ---------------------------------------------------------------------------
# HTML report
# ---------------------------------------------------------------------------

def df_to_html_table(df: pd.DataFrame) -> str:
    return df.to_html(index=False, na_rep="—", classes="data-table", border=0)


def build_report(path: str, df: pd.DataFrame, top_n: int) -> str:
    overview = basic_overview(df)
    col_summary = column_summary(df)

    histograms = make_histograms(df)
    bar_charts = make_bar_charts(df, top_n=top_n)
    heatmap = make_correlation_heatmap(df)

    charts_html = ""
    for title, b64 in histograms + bar_charts + ([heatmap] if heatmap else []):
        charts_html += f"""
        <div class="chart-card">
            <h3>{title}</h3>
            <img src="data:image/png;base64,{b64}" alt="{title}">
        </div>"""

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>CSV Report — {path}</title>
<style>
    body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; margin: 0; padding: 40px;
            background: #f7f8fa; color: #1a1a1a; }}
    h1 {{ margin-bottom: 0; }}
    .subtitle {{ color: #666; margin-top: 4px; margin-bottom: 30px; }}
    .overview-grid {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 40px; }}
    .stat-box {{ background: white; border-radius: 10px; padding: 18px 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.08);
                 min-width: 140px; }}
    .stat-box .value {{ font-size: 28px; font-weight: 700; color: #4C72B0; }}
    .stat-box .label {{ font-size: 13px; color: #666; margin-top: 4px; }}
    table.data-table {{ border-collapse: collapse; width: 100%; background: white; border-radius: 8px;
                         overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
    table.data-table th {{ background: #4C72B0; color: white; padding: 10px 14px; text-align: left; font-size: 13px; }}
    table.data-table td {{ padding: 8px 14px; border-bottom: 1px solid #eee; font-size: 13px; }}
    table.data-table tr:hover td {{ background: #f2f5fb; }}
    section {{ margin-bottom: 40px; }}
    h2 {{ border-bottom: 2px solid #4C72B0; padding-bottom: 8px; }}
    .charts-grid {{ display: flex; flex-wrap: wrap; gap: 20px; }}
    .chart-card {{ background: white; border-radius: 10px; padding: 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }}
    .chart-card img {{ max-width: 100%; border-radius: 6px; }}
    .chart-card h3 {{ font-size: 14px; margin: 0 0 10px 0; color: #333; }}
    footer {{ text-align: center; color: #999; font-size: 12px; margin-top: 60px; }}
</style>
</head>
<body>
    <h1>CSV Data Report</h1>
    <div class="subtitle">Source: <strong>{path}</strong> &nbsp;|&nbsp; Generated: {generated_at}</div>

    <section>
        <h2>Overview</h2>
        <div class="overview-grid">
            <div class="stat-box"><div class="value">{overview['rows']:,}</div><div class="label">Rows</div></div>
            <div class="stat-box"><div class="value">{overview['columns']}</div><div class="label">Columns</div></div>
            <div class="stat-box"><div class="value">{overview['duplicate_rows']}</div><div class="label">Duplicate Rows</div></div>
            <div class="stat-box"><div class="value">{overview['missing_total']}</div><div class="label">Missing Values</div></div>
            <div class="stat-box"><div class="value">{overview['memory_kb']} KB</div><div class="label">Memory Usage</div></div>
        </div>
    </section>

    <section>
        <h2>Column Summary</h2>
        {df_to_html_table(col_summary)}
    </section>

    <section>
        <h2>Charts</h2>
        <div class="charts-grid">
            {charts_html}
        </div>
    </section>

    <footer>Generated by csv_analyzer.py</footer>
</body>
</html>"""
    return html


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Analyze a CSV file and generate an HTML report.")
    parser.add_argument("csv_path", help="Path to the input CSV file")
    parser.add_argument("--output", "-o", default="report.html", help="Output HTML file path (default: report.html)")
    parser.add_argument("--top-n", type=int, default=10, help="Top N categories to show in bar charts (default: 10)")
    args = parser.parse_args()

    df = load_csv(args.csv_path)
    html = build_report(args.csv_path, df, top_n=args.top_n)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✅ Report generated: {args.output}")
    print(f"   Rows: {len(df)} | Columns: {len(df.columns)}")


if __name__ == "__main__":
    main()
