---
doc_id: KB04
title: Apache Kafka - distributed event streaming
category: streaming
technologies: [Kafka, Kafka Connect, Kafka Streams]
level: intermediate
year: 2025
source: Course notes - Big Data option, based on Apache Kafka documentation
author: Group project team
language: en
---

# Apache Kafka

## What Kafka is
Apache Kafka is a distributed, partitioned and replicated commit log used to publish, store and
process streams of events in real time. In a factory it typically ingests machine telemetry,
quality-inspection results or MES events, and feeds stream processors and the data lake.

## Topics, partitions and offsets
Events are written to **topics**. Each topic is split into **partitions**; a partition is an ordered,
append-only sequence of records, each identified by an **offset**. Ordering is only guaranteed
inside a partition, so all events of one machine should use the same key (e.g. `machine_id`), because
the default partitioner sends records with the same key to the same partition.

## Producers and consumers
**Producers** write records. The `acks` setting controls durability: `acks=0` (no wait), `acks=1`
(leader only) and `acks=all` (all in-sync replicas). Since Kafka 3.0 producers default to `acks=all`
with idempotence enabled.

**Consumers** read records and belong to a **consumer group**. Each partition is consumed by exactly
one consumer of a group, so the number of partitions is the upper bound on parallelism inside a group.
Consumers commit their offsets so they can resume after a failure.

## Replication: leader, followers and ISR
Each partition has one **leader** broker and several **followers**. The set of replicas that are
fully caught up is the **ISR** (in-sync replicas). With `replication.factor=3` and
`min.insync.replicas=2`, a write with `acks=all` succeeds only if at least 2 replicas have it, which
tolerates the loss of one broker without data loss.

## Retention
Kafka keeps data for a configurable time (`retention.ms`, default 7 days) or size, independently of
consumption, so several applications can replay the same history. **Log compaction** keeps only the
latest value for each key, useful for state such as the current configuration of each machine.

## Metadata management: ZooKeeper and KRaft
Historically Kafka used ZooKeeper to store cluster metadata. **KRaft** mode (Kafka Raft) removes this
dependency; Kafka 4.0 runs exclusively in KRaft mode.

## Ecosystem
**Kafka Connect** moves data between Kafka and external systems (databases, S3, MQTT brokers) with
connectors; **Kafka Streams** is a Java library for stateful stream processing.
