---
doc_id: KB12
title: OEE and manufacturing KPIs
category: industrial_analytics
technologies: [OEE, MES, KPI dashboards]
level: beginner
year: 2025
source: Course notes - Big Data option, based on Nakajima (1988) Total Productive Maintenance
author: Group project team
language: en
---

# OEE and manufacturing KPIs

## Definition
**OEE (Overall Equipment Effectiveness)** measures how well a machine or line is used compared to its
full potential during planned production time. It was introduced by Seiichi Nakajima within
Total Productive Maintenance (TPM).

**OEE = Availability x Performance x Quality**

## The three factors
- **Availability** = Run time / Planned production time,
  where Run time = Planned production time - Stop time (breakdowns, changeovers).
- **Performance** = (Ideal cycle time x Total count) / Run time.
  It captures small stops and reduced speed. Units must be consistent (e.g. seconds).
- **Quality** = Good count / Total count. It captures scrap and rework, e.g. coils rejected because
  of surface defects detected by the inspection system.

## Worked example
A press is planned for 480 minutes. It stops 60 minutes, so Run time = 420 min.
Ideal cycle time = 1.0 s per part; total count = 19,271 parts; good count = 18,848 parts.
- Availability = 420 / 480 = 0.875 (87.5 %).
- Performance = (1.0 x 19,271) / (420 x 60) = 19,271 / 25,200 = 0.7647 (76.5 %).
- Quality = 18,848 / 19,271 = 0.9781 (97.8 %).
- OEE = 0.875 x 0.7647 x 0.9781 = 0.6545, i.e. about **65.4 %**.

## Benchmarks
- 100 % OEE: perfect production (only good parts, as fast as possible, no stop time).
- **85 %** is considered **world-class** OEE for discrete manufacturing
  (world-class targets: availability 90 %, performance 95 %, quality 99.9 %).
- 60 % is typical for discrete manufacturers; 40 % is common for companies just starting.

## The six big losses
Availability losses: (1) equipment failures, (2) setup and adjustments.
Performance losses: (3) idling and minor stops, (4) reduced speed.
Quality losses: (5) process defects (scrap, rework), (6) reduced yield at start-up.

## Other KPIs
- **Scrap rate** = rejected parts / total parts.
- **First Pass Yield** = parts good the first time / total parts.
- **Throughput** = good units per hour.
- **TEEP** = OEE x Utilisation (planned time / calendar time).
- MTBF and MTTR (see the predictive maintenance document).

## Big Data angle
OEE is computed automatically from MES and machine data: states (run/stop) from PLCs via OPC UA,
counts from sensors, rejects from quality inspection. The gold layer of the lakehouse stores OEE per
machine, line, shift and day for dashboards.
