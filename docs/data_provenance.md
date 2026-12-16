# Dataset Provenance

The dataset referenced by this project is the `sales_data_sample.csv` file listed on Kaggle's [Sample Sales Data page](https://www.kaggle.com/datasets/kyanyoga/sample-sales-data). That listing describes sample order, sales, customer, and shipping data and shows 25 columns. The archive retrieved for local validation contained a 527,958-byte CSV, consistent with the filename and the existing notebook's saved output (2,823 rows, 25 columns).

The dataset is not committed to this repository. A local copy belongs at `data/raw/sales_data_sample.csv`, which is excluded by `.gitignore`.

## Licensing Caveat

The Kaggle page's license metadata labels the listing CC0, but its description credits the original dataset work to María Carina Roldán and states CC BY-NC-SA 3.0. Those statements do not align. This project does not resolve that conflict or grant rights to the data. Confirm the current applicable terms with the publisher before redistributing the dataset or using it commercially.

## Scope Notes

The observed file contains sales, quantity, product-line, order-date, customer, country, and territory fields. The original notebook's saved output reported no profit field and no field named `Region`; the downloaded file provides `Territory` for geographic grouping. The file does not identify a currency unit for sales. Analysis is restricted to actual available columns and does not synthesize profit or margin.