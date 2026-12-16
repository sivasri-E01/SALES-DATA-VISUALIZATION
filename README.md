# SalesScope: An End-to-End Sales Data Analytics and Visualization System

**Reproducible sales analytics using Python, Pandas, and Matplotlib, featuring data quality assessment, product performance analysis, territory insights, and visual reporting.**

This portfolio project upgrades an academic Google Colab notebook into a local Python analysis workflow. It preserves the original notebook, adds explicit data-quality reporting, and exports concise charts and tabular summaries. The project is descriptive analytics only; it does not estimate profit because the available dataset has no profit field.

## Table of Contents

- [Business Problem](#business-problem)
- [Objectives](#objectives)
- [Dataset and Source](#dataset-and-source)
- [Preprocessing](#preprocessing)
- [Exploratory Analysis](#exploratory-analysis)
- [Visualizations](#visualizations)
- [Key Findings](#key-findings)
- [Technology](#technology)
- [Workflow](#workflow)
- [Installation and Execution](#installation-and-execution)
- [Project Structure](#project-structure)
- [Limitations](#limitations)
- [Future Enhancements](#future-enhancements)
- [Author](#author)

## Business Problem

Order-level sales exports can contain inconsistent column names, repeated rows, incomplete values, and time or geography fields that need careful interpretation. This project provides a repeatable first-pass analysis to understand which products and territories contribute the most recorded sales and how sales vary over time, while making data quality visible.

## Objectives

- Inspect dataset shape, types, missing values, exact duplicates, and parsing issues.
- Summarize sales and other numeric measures that are present.
- Compare sales across product lines, territories, countries, and customers when those columns exist.
- Examine monthly sales trends when a usable order date exists.
- Export a small set of readable figures and machine-readable result tables.

## Dataset and Source

| Item | Details |
| --- | --- |
| Dataset | `sales_data_sample.csv` (sample order-level sales data) |
| Source listing | [Kaggle: Sample Sales Data](https://www.kaggle.com/datasets/kyanyoga/sample-sales-data) |
| Source file | `sales_data_sample.csv`, 527,958 bytes in the retrieved archive |
| Observed profile | 2,823 rows and 25 columns, consistent with the original notebook's saved run and retrieved file |
| Included in this repository | No. Place a locally obtained copy at `data/raw/sales_data_sample.csv`; CSVs in this folder are ignored by Git. |
| License note | The Kaggle page currently labels the listing CC0, while its description credits the original work under CC BY-NC-SA 3.0. Verify the applicable terms with the dataset publisher before redistribution or commercial use. |

The notebook output and retrieved CSV include fields such as sales, quantity ordered, price each, order date, product line, territory, country, customer, and order identifiers. There is no profit column in the observed dataset, so profit and profit-margin results are intentionally omitted. The dataset does not define a currency unit for `Sales`; charts therefore show unlabelled recorded sales values rather than assuming a currency. See [dataset provenance notes](docs/data_provenance.md) for the licensing caveat.

The source dataset is not bundled or uploaded by this project. Users are responsible for obtaining it under terms that permit their intended use.

## Preprocessing

The analysis code performs these operations and records relevant counts in `results/tables/data_quality_summary.json`:

1. Reads UTF-8 CSVs, with a Latin-1 fallback for the source file's encoding.
2. Trims column names and surrounding whitespace in text values.
3. Standardizes recognized sales, quantity, price, date, product, territory, country, and customer headers.
4. Counts and removes exact duplicate rows.
5. Converts available sales, quantity, price, and profit fields to numeric values, reporting failed conversions.
6. Parses an available order-date column and counts unparseable non-empty dates.
7. Retains missing values and reports them by column rather than silently imputing or discarding data.

Customer-level sales summaries are generated locally but excluded from version control to avoid publishing customer-specific commercial results.

The original notebook's date detector missed `Orderdate` because it searched for a case-sensitive `Date` substring after title-casing headers. The new workflow normalizes known date aliases and uses the order date for monthly aggregation when available.

## Exploratory Analysis

The analysis includes:

- Dataset dimensions, field types, missing-value percentages, distinct counts, and numeric descriptive statistics.
- Sales distribution and order-line sales versus ordered quantity.
- Sales totals by product line, territory, country, and customer, where available.
- Monthly sales totals derived from parsed order dates rather than month-code correlations.
- Correlation-ready descriptive metrics are limited to sales, quantity, price, and profit only when present; identifiers and period codes are excluded.

No regional or profitability metric is inferred from fields that are not in the file. `Territory` is used as the available geographic grouping; it is not relabeled as a literal `Region` field.

## Visualizations

Figures are created from the supplied local CSV and saved as PNG files under `results/figures/`. They are embedded below after a successful run:

![Order-line sales distribution](results/figures/sales_distribution.png)

![Sales by product line](results/figures/sales_by_product_line.png)

![Monthly sales trend](results/figures/monthly_sales_trend.png)

![Correlation of available business metrics](results/figures/metric_correlations.png)

![Top territories by sales](results/figures/sales_by_territory.png)

![Order-line sales versus quantity](results/figures/sales_vs_quantity.png)

Some figures are conditional: the monthly chart requires a usable date field; category and territory charts require the corresponding dimensions. An output file is created only when the necessary data is present.

## Key Findings

The retrieved CSV contains 2,823 order lines across January 2003 to May 2005, with recorded sales totaling 10,032,628.85 (currency unspecified). Exact duplicate removal changed no rows; the analysis found 5,157 missing cells, no failed numeric conversions, and no invalid order dates. Missingness is concentrated in `ADDRESSLINE2` (2,521 rows), `STATE` (1,486), `Territory` (1,074, 38.04%), and `POSTALCODE` (76).

| Finding | Observed result |
| --- | ---: |
| Highest-sales product line | Classic Cars: 3,919,615.66 (39.07% of recorded sales) |
| Highest-sales territory | EMEA: 4,979,272.41 (49.63% of all recorded sales) |
| Rows with a territory value | 1,749 of 2,823; territory ranking is incomplete |
| Highest monthly sales | November 2004: 1,089,048.01 |
| Sales vs. quantity correlation | 0.55 |
| Sales vs. price correlation | 0.66 |

These are descriptive results for this sample file, not forecasts or causal findings. The territory figure uses only the available territory labels while its share denominator includes all recorded sales. The correlation involving sales and price is not interpreted as an independent business driver because line sales are structurally related to order quantity and unit price. See `results/tables/run_summary.json` for the computed source values. Profit, margin, and causal explanations are outside the evidence available in this dataset.

## Technology

- Python 3.11 or later
- pandas for cleaning and aggregation
- Matplotlib for static charts
- Jupyter for the analysis notebook
- Python `unittest` for focused pipeline tests

## Workflow

```mermaid
flowchart LR
    A[Locally obtained CSV] --> B[Normalize headers and inspect quality]
    B --> C[Clean and parse available fields]
    C --> D[Aggregate sales by available dimensions]
    D --> E[Export figures and result tables]
    E --> F[Interpret findings with source limitations]
```

## Installation and Execution

From the repository root, use the Windows lock for CPython 3.11 or 3.12. Select the corresponding interpreter in your terminal, then create and activate a virtual environment:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-win.lock
```

`requirements-win.lock` pins the direct and transitive dependencies validated on Windows with Python 3.11.17 and 3.12.10. For macOS or Linux, create and activate the environment with `python3 -m venv .venv` and `source .venv/bin/activate`, then install the direct dependencies with `python -m pip install -r requirements.txt`. The portable requirements file does not lock transitive versions; the full tested lock currently targets Windows CPython 3.11 and 3.12.

Obtain `sales_data_sample.csv` from the linked source and place it at `data/raw/sales_data_sample.csv`. The dataset is intentionally excluded from version control. Run the analysis from the repository root:

```powershell
python -m src.sales_analysis
```

To provide a different CSV or output folder:

```powershell
python -m src.sales_analysis --input path/to/sales.csv --output-dir path/to/results
```

Open and run [`notebooks/sales_analysis.ipynb`](notebooks/sales_analysis.ipynb) for the documented notebook workflow. The original [`SALES_DATA_VISUALIZATION.ipynb`](SALES_DATA_VISUALIZATION.ipynb) is retained unchanged for reference; it depends on Google Colab's upload widget and is not the local execution entry point.

Run the test suite from the repository root:

```powershell
python -m unittest discover -s tests -v
```

## Project Structure

```text
.
├── data/
│   └── raw/                    # Local input CSV; ignored by Git
├── docs/
│   └── data_provenance.md
├── notebooks/
│   └── sales_analysis.ipynb    # Portable analysis notebook
├── results/
│   ├── figures/                # Generated PNG charts
│   └── tables/                 # Generated CSV and JSON summaries
├── src/
│   └── sales_analysis.py       # Reusable analysis pipeline and CLI
├── tests/
│   └── test_sales_analysis.py
├── SALES_DATA_VISUALIZATION.ipynb  # Preserved original
├── requirements.txt
└── README.md
```

## Limitations

- The dataset is a sample, not a verified live business feed; its results should not be generalized without business context.
- The file has no profit field, so profitability and margin cannot be measured.
- Territory and country are the available geographic dimensions; there is no dedicated region column.
- The source page's license statements conflict; verify terms before reuse beyond local analysis.
- Missing values are reported, not imputed. The workflow does not claim that every row is a unique order; an order may contain multiple order lines.
- The analysis describes associations and totals; it does not establish causality or forecast future demand.

## Future Enhancements

- Add a verified data dictionary and business definitions from the dataset provider.
- Add transaction-level validation rules once expected ranges and field semantics are known.
- Compare year-over-year performance if the data covers multiple complete years and periods are comparable.
- Add a profit analysis only if a verified profit measure becomes available.
- Automate notebook execution in CI using a small synthetic fixture, without committing the source dataset.

## Author

Repository owner: [sivasri-E01](https://github.com/sivasri-E01). The project is intended as a student data analytics portfolio piece; no additional personal details are inferred here.

## Suggested GitHub Metadata

**Repository description:** Reproducible sales analytics using Python, Pandas, and Matplotlib, featuring data quality assessment, product performance analysis, territory insights, and visual reporting.

**Suggested topics:** `python`, `pandas`, `data-analysis`, `data-visualization`, `sales-analytics`, `matplotlib`, `jupyter-notebook`, `exploratory-data-analysis`