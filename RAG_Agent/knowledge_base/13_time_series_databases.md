---
doc_id: KB13
title: Time-series databases for industrial sensor data
category: storage
technologies: [InfluxDB, TimescaleDB, Prometheus, Grafana]
level: intermediate
year: 2025
source: Course notes - Big Data option, based on InfluxDB and TimescaleDB documentation
author: Group project team
language: en
---

# Time-series databases for industrial sensor data

## Why a dedicated database
Sensor data is a sequence of timestamped measurements: very high write rates, append-only, queried
by time range, aggregated over windows, and mostly needed at full resolution only for recent data.
General-purpose databases handle this poorly at scale. **Time-series databases (TSDB)** are optimised
for this pattern with time-based partitioning, columnar compression and built-in time functions.

## Main products
- **InfluxDB**: purpose-built TSDB. Data points have a **measurement**, **tags** (indexed metadata
  such as `machine=press3`, `line=L2`), **fields** (the values, not indexed) and a timestamp.
  High-cardinality tags (e.g. a unique id per point) must be avoided because they explode the index.
- **TimescaleDB**: an extension of PostgreSQL. Tables become **hypertables** automatically partitioned
  into time **chunks**; full SQL and joins with relational data (machine master data) are available;
  continuous aggregates maintain materialised rollups.
- **Prometheus**: pull-based monitoring TSDB, mainly for IT infrastructure metrics, queried with PromQL.
- **Grafana**: the most common visualisation layer on top of these databases.

## Downsampling and retention
High-frequency data is kept only for a short time (e.g. raw 1 Hz data for 30 days), while
**downsampled** aggregates (1-minute averages, min, max) are kept for years. This reduces storage by
orders of magnitude while keeping long-term trends for predictive maintenance.

## Compression
Timestamps are compressed with delta-of-delta encoding and floating-point values with XOR-based
(Gorilla) encoding; compression ratios of 10x to 20x are common for sensor data.

## Example query (TimescaleDB)
```sql
SELECT time_bucket('5 minutes', ts) AS bucket, machine_id, avg(temperature) AS avg_temp
FROM sensor_readings
WHERE ts > now() - interval '1 day'
GROUP BY bucket, machine_id
ORDER BY bucket;
```

## TSDB or lakehouse?
Use a TSDB for operational monitoring and recent data with low-latency dashboards; use the lakehouse
(Parquet/Delta) for long-term history, cross-domain analytics and machine learning training sets.
Both are often fed by the same Kafka topics.
