---
doc_id: KB03
title: Apache Spark - in-memory distributed processing
category: processing
technologies: [Spark, PySpark, Spark SQL, Structured Streaming]
level: intermediate
year: 2025
source: Course notes - Big Data option, based on Apache Spark 3.5 documentation
author: Group project team
language: en
---

# Apache Spark

## Overview
Apache Spark is a unified engine for large-scale data processing. It keeps intermediate data in
memory whenever possible, which makes it much faster than Hadoop MapReduce for iterative and
interactive workloads. Spark provides APIs in Scala, Java, Python (PySpark), R and SQL, and libraries
for SQL (Spark SQL), streaming (Structured Streaming), machine learning (MLlib) and graphs (GraphX).

## Driver, executors and cluster manager
A Spark application has one **driver** program, which builds the execution plan, and several
**executors**, which run tasks and cache data on worker nodes. Resources are obtained from a cluster
manager: YARN, Kubernetes or Spark standalone.

## RDDs, DataFrames and lazy evaluation
The **RDD** (Resilient Distributed Dataset) is an immutable, partitioned collection that can be rebuilt
from its **lineage** if a partition is lost: this is how Spark achieves fault tolerance without
replicating data in memory. **DataFrames** add a schema and are optimised by the **Catalyst** optimizer
and the **Tungsten** execution engine; they are preferred over raw RDDs.

Operations are either **transformations** (`select`, `filter`, `groupBy`, `join`), which are lazy and
only build a DAG, or **actions** (`count`, `collect`, `write`), which trigger the execution.

## Narrow vs wide transformations, shuffles
Narrow transformations (`map`, `filter`) need data from a single partition. Wide transformations
(`groupByKey`, `reduceByKey`, `join`) require a **shuffle**, i.e. redistributing data across executors.
Each shuffle splits the job into **stages**; each stage is made of **tasks**, one per partition.
Good practice: prefer `reduceByKey` over `groupByKey`, broadcast small tables in joins, and tune
`spark.sql.shuffle.partitions` (default 200).

## Caching
`df.cache()` or `df.persist(StorageLevel.MEMORY_AND_DISK)` keeps a DataFrame that is reused several
times, for example a cleaned sensor table used by several aggregations.

## Example (PySpark)
```python
df = spark.read.parquet("s3://plant/sensors/")
daily = (df.filter(df.status == "RUN")
           .groupBy("machine_id", F.to_date("ts").alias("day"))
           .agg(F.avg("vibration_rms").alias("avg_vib")))
daily.write.mode("overwrite").partitionBy("day").parquet("s3://plant/gold/daily_vibration")
```

## Structured Streaming
Structured Streaming treats a stream as an unbounded table processed in micro-batches (or continuous
mode). It supports event-time windows, watermarks for late data, and exactly-once sinks thanks to
checkpointing. A typical source is Apache Kafka.
