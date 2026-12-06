---
doc_id: KB07
title: Lambda and Kappa architectures for batch and real-time processing
category: architecture
technologies: [Kafka, Spark, Flink, Hadoop]
level: advanced
year: 2023
source: Course notes - Big Data option, based on Marz (Lambda, 2011) and Kreps (Kappa, 2014)
author: Group project team
language: en
---

# Lambda and Kappa architectures

## The problem
Industrial Big Data systems need both **accurate historical analytics** (monthly scrap rate, model
training on years of data) and **low-latency views** (alarm within seconds when a spindle overheats).

## Lambda architecture
Proposed by Nathan Marz, the Lambda architecture has three layers:
1. **Batch layer**: stores the immutable master dataset (e.g. in HDFS) and periodically recomputes
   complete, accurate batch views with MapReduce or Spark.
2. **Speed layer**: processes only recent data in real time (Storm, Flink, Spark Streaming) to
   compensate for the latency of the batch layer; results are approximate and temporary.
3. **Serving layer**: indexes batch views and merges them with real-time views to answer queries
   (Cassandra, HBase, Druid).

Advantage: robust and fault tolerant, since any error can be fixed by recomputing from raw data.
Drawback: **the same logic must be implemented and maintained twice** (batch code and streaming
code), which is complex and error-prone.

## Kappa architecture
Proposed by Jay Kreps (co-creator of Kafka), Kappa removes the batch layer: **everything is a stream**.
All data is kept in a replayable log (Kafka with long retention) and processed by a single stream
processing engine (Apache Flink, Kafka Streams, Spark Structured Streaming). To reprocess history
(new logic, bug fix), a new version of the job replays the log from the beginning and the output
table is switched once it has caught up.

Advantage: one code base, simpler operations. Drawback: replaying very large histories can be slow
and expensive; complex historical analyses are less natural.

## How to choose
- Choose **Kappa** when the logic is the same for real-time and history and the log retention is
  affordable (typical for IoT telemetry and event-driven monitoring).
- Choose **Lambda** when batch analytics are very different from real-time processing, or when huge
  historical recomputations are frequent.
- Modern lakehouses (Delta Lake + Structured Streaming) blur the line: the same table can be written
  by a stream and read in batch.

## Key streaming concepts
**Event time** vs **processing time**; **windows** (tumbling, sliding, session); **watermarks** to
bound lateness; **exactly-once** semantics using checkpoints and transactional sinks.
