---
doc_id: KB08
title: Industry 4.0, IIoT protocols and edge computing
category: industrial_iot
technologies: [OPC UA, MQTT, Modbus, Edge computing, Digital twin]
level: beginner
year: 2025
source: Course notes - Big Data option, based on OPC Foundation and OASIS MQTT specifications
author: Group project team
language: en
---

# Industry 4.0, IIoT and edge computing

## Industry 4.0
Industry 4.0 is the fourth industrial revolution: the integration of cyber-physical systems, the
Industrial Internet of Things (IIoT), cloud computing, Big Data analytics and AI into manufacturing.
The goal is the **smart factory**, where machines, products and information systems communicate to
optimise production in real time. The **ISA-95** standard describes the levels of the automation
pyramid: sensors/actuators (level 0-1), PLC/SCADA (level 2), MES (level 3) and ERP (level 4).

## OPC UA
**OPC UA** (Open Platform Communications Unified Architecture, IEC 62541) is the reference standard
for vendor-independent industrial interoperability. It provides a rich **information model**
(objects, variables, methods, with semantics), client/server and publish/subscribe communication,
and built-in security (authentication, signing and encryption with X.509 certificates).
It is used to read data from PLCs and CNC machines.

## MQTT
**MQTT** is a lightweight publish/subscribe protocol (OASIS standard) running over TCP, ideal for
constrained devices and unreliable networks. Clients publish messages on hierarchical **topics**
(e.g. `plant1/line2/press3/temperature`) to a **broker** (Mosquitto, HiveMQ, EMQX). Three **QoS**
levels exist: QoS 0 (at most once), QoS 1 (at least once), QoS 2 (exactly once). MQTT also supports
retained messages and a "last will" message sent if a client disconnects unexpectedly.
The **Sparkplug B** specification adds a standard payload and state management for IIoT on MQTT.

## Legacy fieldbus protocols
**Modbus** (RTU over serial, or TCP) is a simple, old and widely used master/slave protocol with no
built-in security; PROFINET and EtherNet/IP are industrial Ethernet protocols.

## Edge computing
Sending every raw high-frequency signal to the cloud is costly and slow. **Edge computing** processes
data close to the machines (industrial PC or gateway): filtering, aggregation, feature extraction
(e.g. RMS vibration every second instead of the raw 10 kHz signal) and low-latency inference, for
example running a CNN for visual inspection directly on the production line. Only results and
summaries are sent to the cloud or data lake.

## Digital twin
A **digital twin** is a virtual representation of a physical asset, process or plant, continuously
synchronised with real data. It is used for monitoring, simulation ("what-if" scenarios),
optimisation and predictive maintenance.
