---
doc_id: KB02
title: MapReduce programming model and YARN resource manager
category: processing
technologies: [Hadoop, MapReduce, YARN]
level: beginner
year: 2023
source: Course notes - Big Data option, based on Dean & Ghemawat (2004) and Apache Hadoop documentation
author: Group project team
language: en
---

# MapReduce and YARN

## The MapReduce model
MapReduce, introduced by Google (Dean and Ghemawat, 2004), is a programming model for batch
processing of large datasets in parallel. A job has three phases:
1. **Map**: each mapper reads an input split (usually one HDFS block) and emits intermediate
   key/value pairs, for example `(machine_id, temperature)`.
2. **Shuffle and sort**: the framework groups all values by key and transfers them over the network
   to the reducers. This is the most expensive phase because it involves disk and network I/O.
3. **Reduce**: each reducer receives a key with the list of its values and produces the final output,
   for example the average temperature per machine.

A **combiner** is an optional "mini-reducer" executed on the mapper side to pre-aggregate data and
reduce shuffle volume. It is only valid for associative and commutative operations such as sum or max.

## Word count example
The classic example counts words: the mapper emits `(word, 1)` for every word, the reducer sums
the ones for each word. The same pattern counts defects per production line in an industrial log.

## Limitations
MapReduce writes intermediate results to disk between every job, so iterative algorithms
(machine learning, graph processing) are slow. This limitation motivated in-memory engines such as
Apache Spark, which can be 10 to 100 times faster for iterative workloads.

## YARN: Yet Another Resource Negotiator
Since Hadoop 2, cluster resource management is separated from the processing model by YARN:
- the **ResourceManager** (master) arbitrates CPU and memory among all applications;
- a **NodeManager** runs on every worker and launches **containers** (a bundle of CPU and RAM);
- an **ApplicationMaster** is started per application to negotiate containers and monitor tasks.

Thanks to YARN, the same Hadoop cluster can run MapReduce, Spark, Hive (Tez) or Flink jobs.
Schedulers include the FIFO scheduler, the **Capacity Scheduler** (queues with guaranteed capacity)
and the **Fair Scheduler** (resources shared equally over time).
