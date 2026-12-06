---
doc_id: KB09
title: Predictive maintenance with industrial Big Data
category: industrial_analytics
technologies: [Vibration analysis, Machine learning, LSTM, Spark MLlib]
level: advanced
year: 2025
source: Course notes - Big Data option, based on ISO 13374 and ISO 17359 condition monitoring guidelines
author: Group project team
language: en
---

# Predictive maintenance

## Maintenance strategies
- **Corrective (reactive)** maintenance: repair after failure. Cheap to organise but causes unplanned
  downtime and secondary damage.
- **Preventive** maintenance: replace parts at fixed intervals (time or cycles). Avoids many failures
  but wastes useful life of parts.
- **Condition-based** maintenance: intervene when a measured indicator crosses a threshold.
- **Predictive** maintenance (PdM): use data and models to forecast **when** a failure will occur and
  plan the intervention just in time. Studies commonly report a 25-30 % reduction of maintenance
  costs and 70-75 % fewer breakdowns compared to reactive maintenance.

## Data sources
Vibration (accelerometers), temperature, current/power consumption, acoustic emission, oil analysis,
pressure, machine logs and alarms from SCADA/MES, and maintenance work orders (CMMS) used as labels.

## Feature engineering
Raw high-frequency signals are summarised in windows: RMS, peak, crest factor, kurtosis, spectral
features from the FFT (energy around bearing defect frequencies), trend and rate of change. For
rotating machines, the ISO 10816 / ISO 20816 standards give vibration severity zones.

## Modelling approaches
1. **Anomaly detection** (unsupervised): isolation forest, autoencoders, one-class SVM. Useful when
   failures are rare and unlabelled.
2. **Failure classification**: predict whether the machine will fail within the next N hours
   (random forest, gradient boosting). Classes are highly imbalanced, so use precision/recall,
   F1-score and PR-AUC instead of accuracy.
3. **Remaining Useful Life (RUL) regression**: estimate the number of cycles or hours before failure,
   often with LSTM or 1D-CNN networks on sequences. The NASA C-MAPSS turbofan dataset is a classic
   benchmark. Evaluated with RMSE.

## Reliability KPIs
- **MTBF** (Mean Time Between Failures) = total operating time / number of failures.
- **MTTR** (Mean Time To Repair) = total repair time / number of repairs.
- **Availability** (inherent) = MTBF / (MTBF + MTTR).
Example: MTBF = 400 h and MTTR = 5 h give an availability of 400 / 405 = 98.8 %.

## Big Data architecture for PdM
Sensors -> edge gateway (feature extraction) -> MQTT/Kafka -> stream processing for real-time alerts
-> lakehouse (bronze/silver/gold) -> model training with Spark MLlib or Python -> model served back to
the stream for scoring -> alerts and work orders in the CMMS.
