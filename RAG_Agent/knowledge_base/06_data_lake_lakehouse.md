---
doc_id: KB06
title: Data warehouse, data lake and lakehouse
category: architecture
technologies: [Parquet, Delta Lake, Apache Iceberg, Snowflake]
level: intermediate
year: 2025
source: Course notes - Big Data option, based on Armbrust et al. (2021) "Lakehouse" paper
author: Group project team
language: en
---

# Data warehouse, data lake and lakehouse

## Data warehouse
A data warehouse stores cleaned, structured and integrated data for reporting and BI. Data is
loaded with **ETL** (Extract, Transform, Load) and follows **schema-on-write**: the schema is
enforced before loading. Dimensional models (star schema with fact and dimension tables, Kimball)
are typical. Strengths: performance, consistency, governance. Weaknesses: cost, rigidity, poor
support for unstructured data (images, logs) and machine learning.

## Data lake
A data lake stores raw data of any format (CSV, JSON, images, Parquet) at low cost in object storage
(HDFS, Amazon S3, Azure Data Lake Storage). It uses **schema-on-read** and **ELT**: data is loaded first
and transformed later. Without governance and metadata catalogues, a lake becomes a "data swamp".

## Lakehouse
The lakehouse combines the low-cost open storage of a lake with warehouse features. Open **table
formats** such as **Delta Lake**, **Apache Iceberg** and **Apache Hudi** add on top of Parquet files:
- **ACID transactions** through a transaction log;
- schema enforcement and schema evolution;
- **time travel** (querying a previous version of a table);
- efficient upserts/deletes (MERGE), needed for GDPR erasure requests.

## Medallion architecture
Lakehouses are commonly organised in three layers:
- **Bronze**: raw ingested data, as received (e.g. raw Kafka telemetry);
- **Silver**: cleaned, deduplicated, conformed data (units harmonised, bad sensor values removed);
- **Gold**: business-level aggregates (OEE per line per day, defect rate per shift) for dashboards
  and ML features.

## Columnar file formats
**Parquet** and **ORC** store data by column, with compression and min/max statistics per row group.
Analytical queries read only the needed columns (projection pushdown) and skip row groups using
the statistics (predicate pushdown). Parquet files are typically 5 to 10 times smaller than the
equivalent CSV. **Avro** is row-oriented and preferred for streaming and schema evolution in Kafka.

## Partitioning
Tables are partitioned by a column often used in filters, e.g. `date` or `plant`. Too many small
partitions create the small-files problem; a target of roughly 128 MB to 1 GB per file is common.
