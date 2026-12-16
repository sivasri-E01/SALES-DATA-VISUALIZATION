"""Reproducible descriptive analysis for order-level sales data."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter


COLUMN_ALIASES = {
    "sales": "Sales",
    "sale": "Sales",
    "salesamount": "Sales",
    "amount": "Sales",
    "revenue": "Sales",
    "quantityordered": "Quantity Ordered",
    "quantity": "Quantity Ordered",
    "qty": "Quantity Ordered",
    "units": "Quantity Ordered",
    "priceeach": "Price Each",
    "unitprice": "Price Each",
    "priceperunit": "Price Each",
    "orderdate": "Order Date",
    "date": "Order Date",
    "invoicedate": "Order Date",
    "productline": "Product Line",
    "product": "Product Line",
    "category": "Product Line",
    "item": "Product Line",
    "territory": "Territory",
    "region": "Territory",
    "area": "Territory",
    "zone": "Territory",
    "country": "Country",
    "customername": "Customer Name",
    "profit": "Profit",
}

NUMERIC_COLUMNS = ("Sales", "Quantity Ordered", "Price Each", "Profit")


def _column_key(value: object) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).strip().lower())


def clean_data(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, object]]:
    """Normalize known fields, remove exact duplicate rows, and parse metrics."""
    data = raw.copy()
    normalized_columns = []
    source_columns: dict[str, list[str]] = {}
    for column in data.columns:
        source_name = str(column).strip()
        normalized_name = COLUMN_ALIASES.get(_column_key(source_name), source_name)
        normalized_columns.append(normalized_name)
        source_columns.setdefault(normalized_name, []).append(source_name)

    conflicts = {
        normalized_name: original_names
        for normalized_name, original_names in source_columns.items()
        if len(original_names) > 1
    }
    if conflicts:
        details = "; ".join(
            f"{normalized_name!r} from {original_names!r}"
            for normalized_name, original_names in conflicts.items()
        )
        raise ValueError(f"Column names conflict after normalization: {details}")
    data.columns = normalized_columns

    for column in data.columns:
        data[column] = data[column].map(
            lambda value: value.strip() if isinstance(value, str) else value
        )

    duplicate_rows = int(data.duplicated().sum())
    rows_before_deduplication = len(data)
    missing_before = int(data.isna().sum().sum())
    data = data.drop_duplicates().copy()

    coercion_failures: dict[str, int] = {}
    for column in NUMERIC_COLUMNS:
        if column in data.columns:
            original = data[column]
            converted = pd.to_numeric(original, errors="coerce")
            coercion_failures[column] = int(
                (original.notna() & converted.isna()).sum()
            )
            data[column] = converted

    invalid_dates = 0
    if "Order Date" in data.columns:
        original_dates = data["Order Date"]
        parsed_dates = pd.to_datetime(original_dates, errors="coerce")
        invalid_dates = int((original_dates.notna() & parsed_dates.isna()).sum())
        data["Order Date"] = parsed_dates

    quality = {
        "rows_read": rows_before_deduplication,
        "columns_read": len(raw.columns),
        "exact_duplicate_rows_removed": duplicate_rows,
        "rows_after_deduplication": len(data),
        "missing_cells_before_cleaning": missing_before,
        "missing_cells_after_cleaning": int(data.isna().sum().sum()),
        "numeric_coercion_failures": coercion_failures,
        "invalid_dates": invalid_dates,
    }
    return data, quality


def load_data(input_path: Path) -> tuple[pd.DataFrame, dict[str, object]]:
    """Read a CSV using a tolerant Western-European encoding fallback."""
    if not input_path.is_file():
        raise FileNotFoundError(f"Dataset not found: {input_path}")
    try:
        raw = pd.read_csv(input_path, encoding="utf-8-sig")
    except UnicodeDecodeError:
        raw = pd.read_csv(input_path, encoding="latin-1")
    data, quality = clean_data(raw)
    if "Sales" not in data.columns:
        raise ValueError("The dataset must contain a sales or revenue column.")
    return data, quality


def _column_quality(data: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "column": data.columns,
            "dtype": [str(dtype) for dtype in data.dtypes],
            "missing_values": data.isna().sum().to_numpy(),
            "missing_percent": (data.isna().mean() * 100).round(2).to_numpy(),
            "distinct_values": data.nunique(dropna=True).to_numpy(),
        }
    )


def _sales_summary(data: pd.DataFrame, dimension: str) -> pd.DataFrame:
    return (
        data.dropna(subset=[dimension])
        .groupby(dimension, dropna=True)
        .agg(
            total_sales=("Sales", "sum"),
            order_lines=("Sales", "size"),
            average_line_sales=("Sales", "mean"),
        )
        .sort_values("total_sales", ascending=False)
        .reset_index()
    )


def _monthly_sales(data: pd.DataFrame) -> pd.DataFrame:
    dated_sales = data.dropna(subset=["Order Date", "Sales"]).copy()
    dated_sales["Month"] = dated_sales["Order Date"].dt.to_period("M").astype(str)
    return (
        dated_sales.groupby("Month", as_index=False)["Sales"]
        .sum()
        .sort_values("Month")
    )


def build_tables(data: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Create descriptive summaries only for fields present in the dataset."""
    numeric = [column for column in NUMERIC_COLUMNS if column in data.columns]
    tables = {
        "column_quality": _column_quality(data),
        "descriptive_statistics": data[numeric].describe().T.reset_index(
            names="metric"
        ),
    }
    correlation_columns = [
        column for column in numeric if data[column].nunique(dropna=True) > 1
    ]
    if len(correlation_columns) > 1:
        tables["metric_correlations"] = (
            data[correlation_columns]
            .corr()
            .rename_axis("metric")
            .reset_index()
        )
    for dimension, table_name in (
        ("Product Line", "sales_by_product_line"),
        ("Territory", "sales_by_territory"),
        ("Country", "sales_by_country"),
        ("Customer Name", "sales_by_customer"),
    ):
        if dimension in data.columns:
            tables[table_name] = _sales_summary(data, dimension)
    if "Order Date" in data.columns:
        tables["monthly_sales"] = _monthly_sales(data)
    return tables


def _save_figure(fig: plt.Figure, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def create_charts(
    data: pd.DataFrame, tables: dict[str, pd.DataFrame], output_dir: Path
) -> list[Path]:
    """Save a compact set of charts supported by available columns."""
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    number_format = FuncFormatter(lambda value, _: f"{value:,.0f}")

    sales = data["Sales"].dropna()
    if not sales.empty:
        fig, axis = plt.subplots(figsize=(8, 5))
        axis.hist(sales, bins=30, color="#287D78", edgecolor="white")
        axis.set(title="Order-line sales distribution", xlabel="Sales", ylabel="Order lines")
        axis.xaxis.set_major_formatter(number_format)
        path = output_dir / "sales_distribution.png"
        _save_figure(fig, path)
        created.append(path)

    product_table = tables.get("sales_by_product_line")
    if product_table is not None and not product_table.empty:
        plot_data = product_table.sort_values("total_sales")
        fig, axis = plt.subplots(figsize=(9, max(4, 0.48 * len(plot_data))))
        axis.barh(plot_data["Product Line"], plot_data["total_sales"], color="#287D78")
        axis.set(title="Sales by product line", xlabel="Total sales", ylabel="Product line")
        axis.xaxis.set_major_formatter(number_format)
        path = output_dir / "sales_by_product_line.png"
        _save_figure(fig, path)
        created.append(path)

    monthly = tables.get("monthly_sales")
    if monthly is not None and not monthly.empty:
        fig, axis = plt.subplots(figsize=(10, 5))
        axis.plot(monthly["Month"], monthly["Sales"], marker="o", color="#D66A45")
        axis.set(title="Monthly sales trend", xlabel="Month", ylabel="Total sales")
        axis.xaxis.set_major_locator(plt.MaxNLocator(12))
        axis.tick_params(axis="x", labelrotation=45)
        axis.yaxis.set_major_formatter(number_format)
        path = output_dir / "monthly_sales_trend.png"
        _save_figure(fig, path)
        created.append(path)

    correlation_table = tables.get("metric_correlations")
    if correlation_table is not None and not correlation_table.empty:
        matrix = correlation_table.set_index("metric")
        fig, axis = plt.subplots(figsize=(max(5, 1.15 * len(matrix)), max(4, 0.9 * len(matrix))))
        image = axis.imshow(matrix.to_numpy(), cmap="RdBu_r", vmin=-1, vmax=1)
        axis.set_xticks(range(len(matrix.columns)), labels=matrix.columns, rotation=35, ha="right")
        axis.set_yticks(range(len(matrix.index)), labels=matrix.index)
        axis.set_title("Correlation of available business metrics")
        for row in range(len(matrix.index)):
            for column in range(len(matrix.columns)):
                axis.text(column, row, f"{matrix.iloc[row, column]:.2f}", ha="center", va="center")
        fig.colorbar(image, ax=axis, label="Pearson correlation")
        path = output_dir / "metric_correlations.png"
        _save_figure(fig, path)
        created.append(path)

    territory = tables.get("sales_by_territory")
    if territory is not None and not territory.empty:
        plot_data = territory.head(10).sort_values("total_sales")
        fig, axis = plt.subplots(figsize=(9, max(4, 0.48 * len(plot_data))))
        axis.barh(plot_data["Territory"], plot_data["total_sales"], color="#D66A45")
        axis.set(title="Top territories by sales", xlabel="Total sales", ylabel="Territory")
        axis.xaxis.set_major_formatter(number_format)
        path = output_dir / "sales_by_territory.png"
        _save_figure(fig, path)
        created.append(path)

    if "Quantity Ordered" in data.columns and data["Quantity Ordered"].notna().any():
        points = data.dropna(subset=["Sales", "Quantity Ordered"])
        if not points.empty:
            fig, axis = plt.subplots(figsize=(8, 5))
            axis.scatter(
                points["Quantity Ordered"], points["Sales"],
                alpha=0.55, s=22, color="#426A8C", edgecolors="none"
            )
            axis.set(
                title="Order-line sales versus quantity",
                xlabel="Quantity ordered",
                ylabel="Sales",
            )
            axis.yaxis.set_major_formatter(number_format)
            path = output_dir / "sales_vs_quantity.png"
            _save_figure(fig, path)
            created.append(path)

    return created


def run_analysis(input_path: Path, output_dir: Path) -> dict[str, object]:
    """Run cleaning, summaries, and chart export for a CSV dataset."""
    data, quality = load_data(input_path)
    tables = build_tables(data)
    table_dir = output_dir / "tables"
    chart_dir = output_dir / "figures"
    table_dir.mkdir(parents=True, exist_ok=True)

    for name, table in tables.items():
        table.to_csv(table_dir / f"{name}.csv", index=False)
    quality_path = table_dir / "data_quality_summary.json"
    quality_path.write_text(json.dumps(quality, indent=2), encoding="utf-8")
    charts = create_charts(data, tables, chart_dir)

    findings: dict[str, object] = {
        "row_count_after_deduplication": len(data),
        "column_count": len(data.columns),
        "total_sales": float(data["Sales"].sum()),
        "mean_order_line_sales": float(data["Sales"].mean()),
    }
    product_table = tables.get("sales_by_product_line")
    if product_table is not None and not product_table.empty:
        findings["highest_sales_product_line"] = product_table.iloc[0]["Product Line"]
        findings["highest_sales_product_line_sales"] = float(
            product_table.iloc[0]["total_sales"]
        )
        findings["highest_sales_product_line_share_percent"] = float(
            product_table.iloc[0]["total_sales"] / data["Sales"].sum() * 100
        )
    territory_table = tables.get("sales_by_territory")
    if territory_table is not None and not territory_table.empty:
        findings["highest_sales_territory"] = territory_table.iloc[0]["Territory"]
        findings["highest_sales_territory_sales"] = float(
            territory_table.iloc[0]["total_sales"]
        )
        findings["highest_sales_territory_share_of_all_sales_percent"] = float(
            territory_table.iloc[0]["total_sales"] / data["Sales"].sum() * 100
        )
        findings["rows_with_territory"] = int(data["Territory"].notna().sum())
        findings["rows_missing_territory"] = int(data["Territory"].isna().sum())
    monthly = tables.get("monthly_sales")
    if monthly is not None and not monthly.empty:
        findings["first_month"] = monthly.iloc[0]["Month"]
        findings["last_month"] = monthly.iloc[-1]["Month"]
        peak_month = monthly.loc[monthly["Sales"].idxmax()]
        findings["peak_sales_month"] = peak_month["Month"]
        findings["peak_month_sales"] = float(peak_month["Sales"])

    summary = {"quality": quality, "findings": findings}
    (table_dir / "run_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return {
        "data": data,
        "quality": quality,
        "tables": tables,
        "findings": findings,
        "charts": charts,
        "output_dir": output_dir,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input", type=Path, default=Path("data/raw/sales_data_sample.csv")
    )
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    result = run_analysis(args.input, args.output_dir)
    print(json.dumps({"findings": result["findings"], "charts": [str(p) for p in result["charts"]]}, indent=2))


if __name__ == "__main__":
    main()