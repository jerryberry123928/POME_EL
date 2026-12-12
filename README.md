# GeoDC-EcoNet: All-India Data Centre Economic & Resource Intelligence Platform

GeoDC-EcoNet is a computational engineering-economic decision-support platform for evaluating land acquisition, cooling-resource trade-offs, spatial opportunity costs, and state-level fiscal returns of hyperscale data centres across India. It couples empirical Indian regulatory and utility baselines with three Python modeling engines and an interactive geospatial web dashboard.

---

## Overview

India's tracked hyperscale data centre capacity spans **3,670 MW** across eight metropolitan and coastal clusters (**1,550 MW operational** and **2,120 MW pipeline**). GeoDC-EcoNet models the physical, ecological, and public-finance trade-offs of siting large-scale compute infrastructure across Indian regions, spotlighting Visakhapatnam (Kapuluppada and Madhurawada) alongside national benchmarks in Mumbai, Chennai, Hyderabad, Noida, Bengaluru, Pune, and Kolkata.

### Core Analytical Modules

1. **Parametric Resource & Lifecycle CapEx/OpEx Engine (`models/ml_resource_engine.py`)**
   - Models scale-adjusted Power Usage Effectiveness (PUE), redundant substation demand (MVA), annual electricity consumption (MWh), Water Usage Effectiveness (WUE), daily water withdrawal (kL/day and urban household equivalence), and Scope-2 carbon emissions (CEA grid factor: `0.72 kg CO2/kWh`).
   - Supports IT capacities from 5–300 MW, Uptime Tiers I–IV, four cooling architectures (`evaporative`, `air_cooled`, `liquid_direct_chip`, `immersion`), three Indian climate zones (`coastal_humid`, `inland_semi_arid`, `composite_extreme`), and configurable renewable PPA shares.
   - Dissects non-IT infrastructure CapEx across electrical switchgear/UPS, civil/structural, mechanical cooling, security, and contingency alongside annual OpEx.

2. **Spatial Opportunity Cost & MCDM Resource Strain Optimizer (`models/opportunity_cost_optimizer.py`)**
   - Compares allocating an industrial land parcel to a hyperscale data centre versus competing sectors (IT Software SEZ, Electronics Manufacturing, Pharmaceutical Formulation, and Logistics) in terms of permanent jobs, jobs per acre, annual regional wage bill, peak power demand, and daily water draw.
   - Computes a normalized 0–100 **Composite Resource Strain Index** combining grid load strain (40%), CGWB groundwater aquifer stress (35%), and regional industrial land scarcity (25%).
   - Evaluates statutory stamp-duty and electricity-duty concessions as **Cost-to-Exchequer per Permanent Job**.

3. **Leontief Input-Output & 15-Year Fiscal DCF Simulator (`models/macro_economic_simulator.py`)**
   - Partitions announced capital expenditure into domestic civil/MEP capture (32%) and imported IT/chiller capital leakage (68%), applying Indian construction (`2.15x`) and operational (`1.38x`) Leontief output multipliers.
   - Runs a 15-year discounted cash flow (DCF) simulation of state tax receipts (SGST on domestic construction and local O&M, post-waiver electricity duty, and municipal property tax) against fiscal subsidy outflows to compute **Fiscal NPV**, **Benefit-Cost Ratio (BCR)**, and **Fiscal Breakeven Year**.

---

## Web Platform Features

- **Interactive Geospatial GIS Map:** Built with Leaflet.js, visualizing all eight Indian data centre clusters scaled by IT capacity (MW) alongside 12 individual hyperscale campus profiles (AdaniConneX, Raiden/Google, Sify, Yotta, NTT, CtrlS, Nxtra, AWS, Microsoft, and STT GDC).
- **Regulatory & EIA News Radar:** Filterable feed of environmental clearances, utility tenders, and state policy updates tagged by economic impact category.
- **Interactive Resource & CapEx Simulator:** Real-time sliders for capacity, Tier, cooling topology, climate zone, and renewable PPA share.
- **Opportunity Cost & Fiscal ROI Dashboards:** Live sensitivity controls for acreage, power-duty waiver percentage, waiver duration, and social discount rate.

---

## Empirical Data Corpus (`data/`)

| File | Description |
| :--- | :--- |
| `data/clusters.json` | Geospatial coordinates, operational/pipeline MW capacity, grid feeder status, water risk profiles, and state policies for 8 Indian data centre clusters. |
| `data/facilities.json` | Granular profiles of 12 operational and upcoming Indian hyperscale facilities including acreage, Tier, cooling topology, designed PUE, announced CapEx, and staffing targets. |
| `data/regional_economic_baselines.json` | Cluster-level industrial land circle rates, HT power tariffs, statutory electricity-duty waivers, water tariffs, CGWB groundwater stress indices, and alternative sector productivity baselines for 5 primary hubs. |
| `data/news_feed.json` | Curated regulatory filings, environmental clearances, and infrastructure policy updates. |

Primary data provenance includes MoEFCC PARIVESH environmental clearance filings, Central Electricity Authority (CEA) CO2 baseline databases, Central Ground Water Board (CGWB) dynamic groundwater assessments, Uptime Institute Tier standards, and state industrial/data centre policies.

---

## Project Structure

```text
.
├── server.py                              # Threaded Python HTTP REST server & API router
├── run.sh                                 # Startup helper script
├── index.html                             # Single-page web dashboard
├── vercel.json                            # Static/serverless deployment config
├── api/                                   # Serverless API entrypoint
├── data/
│   ├── clusters.json                      # 8 Indian data centre clusters (3,670 MW total)
│   ├── facilities.json                    # 12 hyperscale facility records
│   ├── regional_economic_baselines.json   # Regional economic & resource baselines
│   └── news_feed.json                     # Regulatory & clearance feed
├── models/
│   ├── ml_resource_engine.py              # Parametric PUE, WUE, CapEx, OpEx & CO2 engine
│   ├── opportunity_cost_optimizer.py      # Spatial opportunity cost & strain optimizer
│   └── macro_economic_simulator.py        # Leontief I-O & 15-year fiscal DCF simulator
├── css/                                   # Dashboard stylesheets
└── js/                                    # Leaflet GIS, interactive simulators & client engine
```

---

## Quickstart

### Prerequisites
- Python 3.9+
- `numpy` (optional fallback included for standard-library execution)

### Run Locally
```bash
git clone https://github.com/jerryberry123928/POME_EL.git
cd POME_EL
./run.sh
```
Or start the server directly:
```bash
python3 server.py
```
Then open `http://localhost:8050` in your browser.

### Run Individual Economic Models from CLI
```bash
python3 models/ml_resource_engine.py
python3 models/opportunity_cost_optimizer.py
python3 models/macro_economic_simulator.py
```

---

## Key Empirical Findings (Visakhapatnam 200 MW / 130-Acre Benchmark)

- **Cooling Water–Energy Trade-Off:** Shifting from evaporative cooling (`8,680 kL/day`, equivalent to 17,360 urban households; PUE `1.211`) to dry air-cooling reduces daily water withdrawal by **95.7%** (`375 kL/day`), at a PUE penalty of `+0.153` (`1.364`) and `+INR 140.8 Cr/yr` OpEx. Direct-to-chip liquid (`PUE 1.135`) and immersion cooling (`PUE 1.087`) outperform evaporative cooling on both metrics.
- **Employment Density Paradox:** Allocating 130 acres to a 200 MW data centre yields `1,203` permanent jobs (`9.25 jobs/acre`; `INR 59 Cr/yr` payroll), whereas an IT Software SEZ on the same parcel supports `36,400` jobs (`280 jobs/acre`; `INR 2,912 Cr/yr` payroll) while consuming **83.8% less electric power**.
- **Regional Resource Strain:** Across five national benchmarks at 200 MW / 130 acres, Visakhapatnam records the lowest Composite Resource Strain Index (`83.3`) compared to Hyderabad (`88.9`), Noida (`93.1`), Chennai (`94.4`), and Mumbai (`96.0`).
- **Fiscal Subsidy Tipping Point:** Under Andhra Pradesh's 5-year 100% electricity-duty waiver, 15-year discounted fiscal NPV remains positive (`+INR 497.2 Cr`, BCR `2.33`, Year-9 breakeven). Extending a 100% waiver to 10 years tips discounted fiscal NPV into deficit (`-INR 16.1 Cr`), whereas a moderate 50%/5-year waiver accelerates breakeven to Year 3 (`+INR 874.4 Cr`, BCR `3.61`).
