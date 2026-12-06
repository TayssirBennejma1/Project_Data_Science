---
doc_id: KB11
title: The Vs of Big Data, data quality and data governance
category: governance
technologies: [Data catalog, Data lineage, GDPR, Great Expectations]
level: beginner
year: 2024
source: Course notes - Big Data option, based on DAMA-DMBOK and the EU GDPR (Regulation 2016/679)
author: Group project team
language: en
---

# The Vs of Big Data, data quality and governance

## The Vs of Big Data
Big Data is commonly characterised by **5 Vs**:
- **Volume**: the quantity of data (terabytes to petabytes), e.g. years of sensor history.
- **Velocity**: the speed at which data is generated and must be processed (streams of telemetry).
- **Variety**: structured tables, semi-structured JSON logs, unstructured images and text.
- **Veracity**: the trustworthiness and quality of the data (noise, missing values, bias).
- **Value**: the business benefit extracted from the data.
Some authors add **Variability** and **Visualization**.

## Data quality dimensions
The usual dimensions are **accuracy**, **completeness** (no missing values), **consistency** (same value
across systems), **timeliness** (data available when needed), **validity** (conforms to format and
rules, e.g. temperature within physical limits) and **uniqueness** (no duplicates).
Industrial examples: a frozen sensor sending the same value (accuracy), gaps when the gateway is
offline (completeness), different units such as Celsius vs Fahrenheit (consistency).
Tools such as Great Expectations or Deequ express these rules as automated tests in pipelines.

## Metadata
Metadata is "data about data". Three kinds are distinguished:
- **technical** metadata: schema, types, file format, location, size;
- **business** metadata: definitions, owner, sensitivity, domain;
- **operational** metadata: creation date, last update, lineage, pipeline run, quality score.
A **data catalog** (Apache Atlas, DataHub, Unity Catalog) centralises metadata so data can be found,
understood and trusted. In RAG systems, metadata attached to chunks (source, date, category) enables
filtering, citation and access control.

## Data lineage
Lineage traces where data comes from and which transformations it went through (bronze -> silver ->
gold). It is needed for debugging, impact analysis and audits.

## Governance and GDPR
Data governance defines roles (data owner, data steward), policies and access rules. When personal
data is involved (operators' badge ids, HR data), the GDPR applies: lawful basis, purpose limitation,
data minimisation, storage limitation, right of access and **right to erasure**, and notification of
breaches to the authority within 72 hours. Pseudonymisation and role-based access control are common
technical measures.
