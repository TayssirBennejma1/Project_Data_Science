---
doc_id: KB05
title: NoSQL databases and the CAP theorem
category: storage
technologies: [Cassandra, MongoDB, HBase, Redis]
level: intermediate
year: 2024
source: Course notes - Big Data option, based on Brewer (2000) and vendor documentation
author: Group project team
language: en
---

# NoSQL databases and the CAP theorem

## Why NoSQL
Relational databases scale vertically and enforce a fixed schema with ACID transactions. NoSQL
databases were designed to scale **horizontally** over many servers and to store semi-structured data
with flexible schemas. They usually favour **BASE** (Basically Available, Soft state, Eventual
consistency) over strict ACID.

## The four NoSQL families
- **Key-value stores**: Redis, Amazon DynamoDB. Very fast lookups by key; used for caches and sessions.
- **Document stores**: MongoDB, Couchbase. JSON/BSON documents with nested fields; flexible schemas.
- **Wide-column stores**: Apache Cassandra, Apache HBase. Rows with dynamic columns, partitioned by key,
  ideal for time series and write-heavy workloads.
- **Graph databases**: Neo4j. Nodes and relationships; used for supply-chain or genealogy queries.

## CAP theorem
Brewer's CAP theorem states that a distributed data store cannot guarantee simultaneously
**Consistency** (every read sees the latest write), **Availability** (every request gets a response)
and **Partition tolerance** (the system keeps working despite network partitions). Since network
partitions are unavoidable, the real choice during a partition is between **CP** and **AP**:
- CP systems: HBase, MongoDB (default, with majority write concern) refuse some requests to stay
  consistent;
- AP systems: Cassandra, DynamoDB stay available and converge later (eventual consistency).

## Apache Cassandra in detail
Cassandra is a masterless ring: every node is equal and data is distributed with **consistent
hashing** of the partition key. The **replication factor** (often 3) defines how many nodes hold each
row. Consistency is **tunable** per query: `ONE`, `QUORUM`, `ALL`. If R + W > RF (reads + writes
replicas greater than the replication factor), reads are strongly consistent, e.g. QUORUM/QUORUM with
RF = 3. Writes go to a commit log and a memtable, then are flushed to immutable SSTables that are
merged by compaction.

Data modelling in Cassandra is **query-driven**: one table per query, with a partition key such as
`(machine_id, day)` and a clustering key `ts` to store sensor readings in time order.

## MongoDB in detail
MongoDB stores documents in collections, supports secondary indexes and an aggregation pipeline.
It scales with **replica sets** (one primary, several secondaries, automatic failover) and
**sharding** on a shard key.
