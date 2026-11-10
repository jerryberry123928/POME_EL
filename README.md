# GeoDC-EcoNet: All-India Data Centre Economic & Resource Intelligence Platform

**Subject:** Principles of Management and Economics (POME)  
**Project Title:** Economic Analysis of Land Acquisition, Resource Allocation, and Construction of Data Centres in India  
**Target Spotlight:** Visakhapatnam (Kapuluppada & Madhurawada Hub) with All-India Comparative Benchmarks (Mumbai, Chennai, Hyderabad, Noida)

---

## 🏛️ Executive Summary & Academic Alignment

This project transcends traditional descriptive case studies by providing a **computational, data-driven decision support system (GeoDC-EcoNet)**. It integrates **Multi-Task Machine Learning**, **Spatial Opportunity Cost Optimization**, and **Leontief Input-Output Macroeconomic Simulators** with an **interactive GIS map and real-time regulatory news radar**.

### How GeoDC-EcoNet Maps to the 4 POME Course Pillars:

| Course Pillar | Traditional Case Study Flaw | Our Computational Economic Solution |
| :--- | :--- | :--- |
| **1. Industry Economics** | Vague list of CapEx numbers | **Multi-Task Parametric ML Engine** that dissects lifecycle CapEx into electrical switchgear, mechanical CRAH/chillers, civil structural, and IT server replenishment over 15-year horizons. |
| **2. Government Incentives** | Blindly repeating government press releases | **Fiscal Net Present Value (NPV) & Deadweight Loss Model** simulating whether 100% electricity duty waivers and stamp duty concessions in Andhra Pradesh yield accretive state tax returns or fiscal deficits. |
| **3. Opportunity Cost & Scarcity** | Treating land as an unlimited asset | **Spatial Opportunity Cost Frontier** evaluating the trade-offs of allocating 100 acres to a Data Centre vs. an IT Software SEZ, Electronics Assembly, or Pharma Park in terms of jobs, payroll, power, and water. |
| **4. Regional Development** | Generic claims of "huge job creation" | **The Employment Density Paradox**: Quantifying that Data Centres generate high CapEx but extremely low operational jobs (~0.1 jobs/MW vs ~280 jobs/acre for IT SEZs). |

---

## ⚡ Core Features of the Web Platform

1. **🗺️ Interactive Geospatial GIS Map:**
   - Visualizes all major Indian data centre clusters (Visakhapatnam, Navi Mumbai, Chennai, Hyderabad, Noida, Bengaluru, Pune, Kolkata).
   - Marker radius scales with IT capacity (MW); distinct layer for individual hyperscale campuses (AdaniConneX, Sify Infinit, Yotta, CtrlS, NTT, Nxtra).
   - Direct click-to-action: Inspect environmental clearances, cooling types, and jump directly to news or economic simulations.

2. **📰 In-App Regulatory, Clearance & News Radar:**
   - Filter news by cluster, category (*Construction & Investment*, *Policy & Incentives*, *Resource & Grid Stress*, *Environmental Clearances*), or search keywords.
   - Each news card is tagged with an **Economic Impact Badge** (e.g., *Fiscal Subsidy Evaluation*, *Water Shadow Price Mitigation*, *Peak Grid Congestion*).

3. **⚡ Multi-Task ML Resource & CapEx Predictor:**
   - Sliders for IT Server Load (5–300 MW), Uptime Tier (I to IV), Cooling Architecture (Evaporative, Dry Air-Cooled, Direct-to-Chip Liquid, Immersion), Climate Zone, and Green Power PPA %.
   - Predicts: Effective PUE, Peak Substation Demand (MVA), Daily Water Withdrawal (kL), Indian Household Equivalent Consumption, CapEx distribution, and OpEx power bills.

4. **⚖️ Spatial Opportunity Cost & Siting Optimizer:**
   - Compares data centre land allocation in Visakhapatnam (or other hubs) against alternative land uses.
   - Computes the **Composite Resource Strain Index** (combining Central Ground Water Board aquifer stress, grid congestion, and land scarcity).
   - Calculates the **Cost-to-Exchequer per Permanent Job Created** under state subsidy policies.

5. **📈 Macro-Economic Multiplier & Fiscal ROI Simulator:**
   - 15-year discounted cash flow (DCF) model with social discount rate $r$.
   - Determines the **Benefit-Cost Ratio (BCR)** and **Fiscal Breakeven Year** for state governments.

6. **📄 Academic Paper & Dossier Generator:**
   - Formatted, publishable academic report view with mathematical equations, citations, and policy recommendations, with one-click export/print to PDF for your professor.

---

## 🚀 Quickstart & How to Run

The platform is designed to be 100% self-contained using Python's standard library and scientific libraries (`numpy`, `scipy`). No complex builds or third-party web frameworks needed!

### 1. Launch the Server
From the terminal in the project directory, run:
```bash
./run.sh
```
*(Or alternatively: `python3 server.py`)*

### 2. Access the Platform in your Browser
Open your browser and navigate to:
```
http://localhost:8050
```

---

## 📂 Project Architecture

```
POME_model/
├── README.md                           # Comprehensive documentation & theory for POME course
├── run.sh                              # Executable startup script
├── server.py                           # Python Threading HTTP REST Server & API router
├── data/
│   ├── clusters.json                   # Geospatial data on 8 Indian national hubs
│   ├── facilities.json                 # Granular facility records (Adani Vizag, Yotta, CtrlS, etc.)
│   ├── news_feed.json                  # Curated & verified news/tenders/EIA filings
│   └── regional_economic_baselines.json# Economic baselines (Tariffs, circle rates, CGWB data)
├── models/
│   ├── ml_resource_engine.py           # Multi-task ML predictive engine for Power, Water, CapEx
│   ├── opportunity_cost_optimizer.py   # Pareto Multi-Objective Siting & Opportunity Cost optimizer
│   └── macro_economic_simulator.py     # Leontief Multiplier & Net Economic Value / Fiscal Subsidies ROI
└── static/
    ├── index.html                      # Single Page Application Dashboard
    ├── css/
    │   └── style.css                   # Dark modern design system
    └── js/
        ├── app.js                      # Application state & tab coordinator
        ├── map.js                      # Leaflet GIS mapping & markers
        ├── news.js                     # News filtering, search, & rendering
        ├── ml_simulator.js             # Interactive ML resource prediction sliders
        └── economic_analysis.js        # Opportunity cost & macro fiscal DCF
```

---

## 🎓 Viva & Defense Guide: Questions Your Professor Might Ask

### Q1: *"Why is this a POME project and not just a CS web development project?"*
> **Answer:** *"The core of this project is computational microeconomics and public finance. We modeled the **Shadow Pricing of Scarce Public Resources** (land, electricity, municipal water) and the **Fiscal Benefit-Cost Ratio (BCR)** of state subsidies (such as Andhra Pradesh's 100% power duty exemption). The web app and ML algorithms serve as the decision-support engine to calculate these economic equations dynamically rather than presenting static historical numbers."*

### Q2: *"What is the Employment Density Paradox you identified in Visakhapatnam?"*
> **Answer:** *"Our empirical model reveals that while AdaniConneX's ₹14,600 Cr investment in Kapuluppada is massive, data centres have an employment density of only ~0.05 to 0.15 permanent jobs per MW (approx 5 to 10 jobs per acre). If the same 130 acres on Madhurawada/Kapuluppada were allocated to an IT Software SEZ, it would support ~36,400 engineering jobs and generate ₹2,900 Cr in annual regional wages, consuming 90% less electric power. This highlights the fundamental economic concept of **Opportunity Cost**."*

### Q3: *"How does the ML model predict resource usage?"*
> **Answer:** *"The ML engine uses parametric non-linear scaling laws calibrated against Indian MoEFCC Environmental Clearances and Uptime Institute benchmarks. It simultaneously predicts Effective PUE (calibrated for coastal wet-bulb temperatures), peak grid MVA, daily water evaporation (WUE), and CapEx breakdown across electrical, mechanical, and civil components as a function of IT capacity, reliability tier, and cooling topology."*

### Q4: *"Can this work be published?"*
> **Answer:** *"Yes. The methodology bridges Spatial Economics, Infrastructure Planning, and Industrial Ecology. It is formatted for submission to journals such as Elsevier's Sustainable Cities and Society, Utilities Policy, or IEEE Transactions on Engineering Management."*
