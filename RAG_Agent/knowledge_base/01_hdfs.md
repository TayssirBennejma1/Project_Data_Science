---
doc_id: KB01
title: Hadoop Distributed File System (HDFS)
category: storage
technologies: [Hadoop, HDFS]
level: beginner
year: 2024
source: Course notes - Big Data option, based on Apache Hadoop documentation
author: Group project team
language: en
---

# Hadoop Distributed File System (HDFS)

## Purpose
HDFS is the storage layer of the Apache Hadoop ecosystem. It is designed to store very large files
(gigabytes to petabytes) on clusters of commodity servers and to provide high-throughput sequential
access rather than low-latency random access. Its design follows the "write once, read many" model:
files are appended or replaced, not edited in place.

## Architecture: NameNode and DataNodes
HDFS uses a master/worker architecture. The **NameNode** is the master: it keeps the namespace
(directory tree, file names, permissions) and the mapping of every file to its blocks in memory.
The **DataNodes** are the workers: they store the actual blocks on their local disks, send heartbeats
every 3 seconds to the NameNode and report the list of blocks they hold (block reports).
A **Secondary NameNode** (or a Standby NameNode in a high-availability setup) periodically merges the
edit log with the fsimage checkpoint so that the NameNode can restart quickly.

## Blocks
Files are split into large blocks. The default HDFS block size is **128 MB** (it was 64 MB in Hadoop 1).
Large blocks reduce the amount of metadata held by the NameNode and minimise disk seek time compared
to transfer time. A file smaller than one block does not occupy a full block on disk.
The "small files problem" appears when millions of tiny files exhaust NameNode memory, because each
file, directory and block costs roughly 150 bytes of NameNode heap.

## Replication and fault tolerance
Each block is replicated on several DataNodes. The default **replication factor is 3**.
With **rack awareness**, the default placement policy puts the first replica on the writer's node,
the second replica on a node in a different rack and the third on another node of that second rack.
This survives the loss of an entire rack while limiting cross-rack traffic. When a DataNode stops
sending heartbeats, the NameNode marks it dead and re-replicates its blocks elsewhere.

## Data locality
Processing engines (MapReduce, Spark) try to schedule tasks on the node that already stores the
block: "move computation to the data, not data to the computation". This is one of the key reasons
why Hadoop scales on cheap hardware.

## Typical commands
- `hdfs dfs -put sensors.csv /data/raw/` uploads a file.
- `hdfs dfs -ls /data/raw` lists a directory.
- `hdfs fsck /data -files -blocks` checks block health and replication.
- `hdfs dfs -setrep 2 /data/archive` changes the replication factor.
