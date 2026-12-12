# GeoDC-EcoNet: Model Working & Presentation Guide

**Project:** Economic Analysis of Land Acquisition, Resource Allocation, and Construction of Data Centres in India  
**Course:** Principles of Management and Economics (POME) — RV College of Engineering  
**Spotlight Case:** Visakhapatnam (Kapuluppada & Madhurawada, 200 MW, 130 Acres, ₹14,634 Cr) benchmarked against Mumbai, Chennai, Hyderabad, and Noida.

---

## PART 1: How the Model Works (Math, Formulas & Calculations)

GeoDC-EcoNet is powered by **three coupled Python engines** reading real Indian baselines (industrial land rates, HT power tariffs, CGWB groundwater stress, CEA carbon factors, and MoEFCC facility filings).

### Engine 1: Resource, Power, Water & CapEx Predictor (`models/ml_resource_engine.py`)
Takes **IT Load ($P_{\text{IT}}$ in MW)**, **Uptime Tier (I–IV)**, **Cooling Type**, **Climate Zone**, and **Green Power %** and computes:

1. **Effective PUE (Power Usage Effectiveness):**
   Larger campuses get a small efficiency boost (economies of scale), while Indian heat/humidity adds a penalty:
   $$\eta_{\text{scale}} = \text{clip}\!\left(1 - 0.035 \log_{10}\!\left(\frac{P_{\text{IT}}}{10} + 1\right),\, 0.92,\, 1.05\right)$$
   $$\text{PUE} = (1.0 + \delta_{\text{cooling}} + \delta_{\text{climate}}) \times \eta_{\text{scale}}$$
   * *Cooling overhead ($\delta_{\text{cooling}}$):* Evaporative = `0.22`, Dry Air-Cooled = `0.38`, Direct Liquid = `0.14`, Immersion = `0.09`.
   * *Climate penalty ($\delta_{\text{climate}}$):* Coastal Humid (Vizag/Mumbai/Chennai) = `0.05`, Semi-Arid (Hyderabad) = `0.03`, Composite (Noida) = `0.07`.

2. **Power, Substation & Annual Energy:**
   $$P_{\text{peak}} = P_{\text{IT}} \times \text{PUE}, \qquad S_{\text{substation}} = 1.28 \times P_{\text{peak}} \text{ (MVA)}$$
   $$E_{\text{annual}} = P_{\text{peak}} \times 8760 \times 0.85 \text{ (MWh/yr, at 85\% load factor)}$$

3. **Water Usage (WUE) & Household Equivalence:**
   $$\text{WUE}_{\text{eff}} = \text{WUE}_{\text{base}} \times \mu_{\text{climate}}, \qquad W_{\text{day}} = 20.4 \times P_{\text{IT}} \times \text{WUE}_{\text{eff}} \text{ (kL/day)}$$
   * *Urban Household Equivalence:* Assumes **500 L/day per Indian urban household**, so $\text{Households} = (W_{\text{day}} \times 1000) / 500$.

4. **CapEx, OpEx & Carbon Footprint:**
   * **Non-IT Infrastructure CapEx:** Base is **₹50 Cr/MW** (Tier III), multiplied by Tier redundancy factor (`0.75` Tier I, `0.88` Tier II, `1.00` Tier III, `1.25` Tier IV):
     $$K_{\text{infra}} = 50 \times \tau_{\text{Tier}} \times P_{\text{IT}} \quad (\text{split: 44\% Electrical, 22\% Civil, 16–28\% Cooling, 7\% Security})$$
   * **IT Hardware CapEx:** $K_{\text{IT}} = 125 \times P_{\text{IT}}$ (servers/GPUs over lifecycle).
   * **Annual OpEx:** Power bill (`₹7.20/kWh` base) + Water bill (`₹75/kL`) + O&M (`4.5%` of $K_{\text{infra}}$).
   * **Scope-2 Carbon:** $C_{\text{CO}_2} = 0.72 \times (1 - \gamma_{\text{green}}) \times E_{\text{annual}}$ (using CEA's `0.72 kg CO2/kWh` grid factor).

---

### Engine 2: Spatial Opportunity Cost & Resource Strain (`models/opportunity_cost_optimizer.py`)
Answers the core economics question: ***"What do we give up by putting a Data Centre on this exact 130-acre plot instead of an IT Park, Electronics plant, or Pharma park?"***

1. **Opportunity Cost (Foregone Jobs & Payroll):**
   * **DC Permanent Jobs:** $L_{\text{DC}} = \lceil 1.6 P_{\text{IT}} + 18 \rceil + \lceil 4.2 P_{\text{IT}} + 25 \rceil$ (direct tech + indirect security/facility staff).
   * **Alternative Sector Jobs & Wages:** $\text{Jobs}_{\text{alt}} = \text{Acres} \times \text{Jobs/Acre}$, $\text{Payroll}_{\text{alt}} = \text{Acres} \times \text{Wage Bill/Acre}$.
   * **Opportunity Cost:** $\Delta L = \text{Jobs}_{\text{alt}} - L_{\text{DC}}$ and $\Delta Y = \text{Payroll}_{\text{alt}} - \text{Payroll}_{\text{DC}}$.

2. **Composite Resource Strain Index (0 to 100):**
   $$\text{Strain} = 0.40\,S_{\text{grid}} + 0.35\,S_{\text{water}} + 0.25\,S_{\text{land}}$$
   Combines power load pressure ($S_{\text{grid}}$), CGWB aquifer stress $\times$ water draw ($S_{\text{water}}$), and local industrial land price ($S_{\text{land}}$).

3. **Cost-to-Exchequer per Permanent Job:**
   $$\text{Cost per Job} = \frac{\text{Stamp Duty Rebate (7\%)} + 5 \times \text{Annual Power Subsidy}}{L_{\text{DC}}}$$

---

### Engine 3: Macro-Economic Multiplier & 15-Year Fiscal DCF (`models/macro_economic_simulator.py`)
Evaluates whether state subsidies actually pay for themselves over **15 years** (Years 1–2 construction, Years 3–15 operation) at an **8% social discount rate**.

1. **Leontief Input-Output Spillovers & Import Leakage:**
   * Only **32%** of announced CapEx stays domestic (civil/MEP labor); **68%** leaks abroad (imported GPUs, server blades, chillers).
   * **Construction Boost:** $0.32 \times \text{CapEx} \times 2.15$ (Leontief construction multiplier).
   * **Operational Annual Injection:** $0.025 \times \text{CapEx} \times 1.38$ (Leontief operational multiplier).

2. **15-Year Fiscal NPV & Benefit-Cost Ratio (BCR):**
   $$\text{NPV}_{\text{fiscal}} = \sum_{t=1}^{15} \frac{\text{State Tax Revenue}_t - \text{Subsidy Outflow}_t}{(1 + 0.08)^t}, \qquad \text{BCR} = \frac{\sum \text{Revenues}}{\sum \text{Subsidies}}$$
   * *Revenues:* 9% SGST on domestic construction & local O&M + collected electricity duty (8% of power bill after waiver expires) + 0.3% municipal property tax.
   * *Subsidies:* Upfront stamp/facilitation rebate (1.5% in Yrs 1–2) + waived electricity duty during the subsidy window.
   * *Verdict Rules:* $\text{BCR} \ge 1.5$ = **Fiscally Sustainable**, $1.0 \le \text{BCR} < 1.5$ = **Marginal Risk**, $\text{BCR} < 1.0$ or $\text{NPV} < 0$ = **Deadweight Loss / Deficit**.

---

### Quick Cheat-Sheet: Key Verified Numbers (Vizag 200 MW, 130 Acres, ₹14,634 Cr)

| Metric | Value | Why It Matters in Presentation |
| :--- | :--- | :--- |
| **National Tracked Capacity** | **3,670 MW** (1,550 op + 2,120 pipeline) | Sets national scale across 8 Indian clusters |
| **Evaporative vs. Air-Cooled Water** | **8,680 kL/day** vs. **375 kL/day** | **95.7% water drop** (17,360 → 750 urban households) |
| **Air-Cooled Penalty** | **PUE 1.21 → 1.36** (+₹140.8 Cr/yr OpEx) | Shows the real energy-vs-water trade-off |
| **DC vs. IT SEZ Jobs (130 Acres)** | **1,203 jobs** vs. **36,400 jobs** | **30.3× Employment Density Paradox** |
| **DC vs. IT SEZ Annual Payroll** | **₹59 Cr/yr** vs. **₹2,912 Cr/yr** | **49.4× wage gap**, while IT SEZ uses **83.8% less power** |
| **Composite Resource Strain** | **Vizag 83.3** vs. **Mumbai 96.0** | Proves Vizag is the lowest-strain greenfield hub |
| **Import Leakage** | **68% (₹9,951 Cr)** leaks out | Only 32% (₹4,683 Cr) creates ₹10,068 Cr local civil output |
| **AP 5-Yr 100% Power Waiver** | **NPV +₹497.2 Cr**, BCR **2.33**, BE **Yr 9** | Fiscally viable, costs **₹0.447 Cr/job** to exchequer |
| **10-Yr 100% Power Waiver** | **NPV −₹16.1 Cr**, BCR **1.14**, BE **>15 Yrs** | **Tipping point:** extending waivers causes a fiscal deficit |

---

## PART 2: Presentation & Viva Strategy (Features, Novelty & Demo Flow)

### 1. Why This Project Stands Out (Novelty for POME Professors)
Most student POME projects are static PowerPoint case studies copying numbers from news articles. **GeoDC-EcoNet** stands out in four ways:
1. **Computational Economics (Not Just a Web App):** It dynamically solves real micro/macroeconomic concepts—**Opportunity Cost**, **Shadow Pricing of Scarce Resources**, **Leontief Input-Output Multipliers**, and **Fiscal NPV/BCR**—on live user-adjustable parameters.
2. **Counters the "Headline CapEx Hype":** Instead of blindly praising a ₹14,634 Cr investment, the model quantitatively exposes the **Employment Density Paradox** (high capital, ultra-low jobs/acre) and **68% import leakage**.
3. **Real Indian Regulatory Grounding:** Built on actual Indian data—CGWB groundwater stress indices, state HT tariffs, CEA grid emission factors, and real environmental disputes (like Vizag's Mudasarlova Reservoir scrutiny).
4. **Actionable Policy Thresholds:** Doesn't just criticize subsidies—it identifies the exact **5-year vs. 10-year tipping point** and proposes **resource-conditioned subsidies** (tying power waivers to low-water cooling or treated sewage water).

---

### 2. Platform Features to Showcase Live
1. **Interactive All-India GIS Map:** 8 clusters sized by MW capacity + clickable individual hyperscale campuses (AdaniConneX, Google/Raiden, Sify, Yotta, CtrlS, NTT, Nxtra) with environmental clearance status.
2. **Regulatory & EIA News Radar:** Filterable feed tagged with economic impact badges (*Fiscal Subsidy Evaluation*, *Water Shadow Price Mitigation*, *Peak Grid Congestion*).
3. **Multi-Task Resource & CapEx Simulator:** Live sliders for MW load, Tier (I–IV), cooling type, climate zone, and green power %—instantly updating PUE, daily water (kL & household equivalents), CapEx breakdown, and CO₂.
4. **Spatial Opportunity Cost Optimizer:** Side-by-side comparison of allocating the exact same acreage to a Data Centre vs. IT SEZ, Electronics Manufacturing, or Pharma Park + Composite Resource Strain gauge.
5. **15-Year Macro-Fiscal DCF Simulator:** Interactive subsidy waiver % and duration sliders plotting the 15-year cumulative discounted NPV curve, BCR, and breakeven year.
6. **Built-in Academic Dossier & IEEE Paper:** One-click printable dossier inside the app, backed by your compiled 6-page IEEE LaTeX paper.

---

### 3. Recommended 6-Minute Live Demo Script (Split for 3 Students)

* **Student 1 — Problem Context, GIS Map & Data Corpus (2 mins):**
  * Open `http://localhost:8050` → Show the **All-India GIS Map** (3,670 MW across 8 hubs).
  * Click **Visakhapatnam** → Highlight the AdaniConneX/Google 200 MW, 130-acre campus and mention the Mudasarlova Reservoir water controversy in the **News Radar**.
  * *Takeaway line:* *"Headline numbers only show ₹14,634 Cr CapEx; we built GeoDC-EcoNet to calculate the hidden land, water, grid, and taxpayer costs."*

* **Student 2 — Live ML Resource & Opportunity Cost Demo (2 mins):**
  * Open **Resource & CapEx Simulator** → Set `200 MW`, `Tier IV`, `Coastal Humid`. Switch cooling live from **Evaporative** (`8,680 kL/day` = 17,360 homes) to **Air-Cooled** (`375 kL/day`, 95.7% drop, PUE jumps to `1.36`) and **Direct Liquid / Immersion** (best of both worlds).
  * Switch to **Opportunity Cost Optimizer** (`Vizag`, `130 acres`, `200 MW`) → Point directly at the **Employment Density Paradox**: `1,203 jobs` vs. `36,400 jobs` for an IT SEZ (`83.8%` less power), while noting Vizag still has the lowest Resource Strain (`83.3`) vs. Mumbai (`96.0`).

* **Student 3 — Fiscal DCF, Policy Verdict & IEEE Paper (2 mins):**
  * Open **Macro-Fiscal DCF Simulator** (`200 MW`, `₹14,634 Cr`) → Show **68% import leakage** vs. **₹10,068 Cr** domestic construction spillover.
  * Slide the **100% Power Waiver Duration** from **5 years** (`NPV +₹497 Cr`, Year-9 breakeven) to **10 years** (`NPV −₹16.1 Cr`, **Net Deficit!**), then show **50% for 5 years** (Year-3 breakeven, `NPV +₹874 Cr`).
  * Conclude with the **3 Policy Recommendations**: (1) tie subsidies to WUE ≤ 0.5 L/kWh or STP water, (2) cap waivers at 5 years, (3) hybrid SEZ zoning (20–30% IT offices alongside server halls).

---

### 4. Likely Viva Questions & Crisp 15-Second Answers

* **Q: *"Is this a CS project or a POME (Economics) project?"***  
  **A:** *"It's computational microeconomics and public finance. The Python code is just the calculator—the core contribution is modeling Opportunity Cost, Shadow Pricing of water/grid resources, Leontief Input-Output multipliers, and 15-year Fiscal NPV/BCR of state subsidies."*

* **Q: *"Why does a Data Centre have 68% import leakage?"***  
  **A:** *"Because in a hyperscale/AI campus, ~68% of total capital goes to imported GPUs, server blades, networking fabric, and specialized chillers. Only ~32% goes to domestic civil construction, electrical switchgear, and local MEP labor."*

* **Q: *"Are you saying Andhra Pradesh shouldn't allow Data Centres?"***  
  **A:** *"No—our model shows Vizag actually has the lowest Resource Strain (83.3) in India compared to Mumbai (96.0) or Chennai (94.4). We argue for **conditional subsidies**: welcome DCs, but cap power waivers at 5 years and mandate low-water cooling or treated sewage water."*

* **Q: *"Where did your numbers come from—are they made up?"***  
  **A:** *"No—all baseline parameters are grounded in Indian public sources: CEA's CO₂ baseline (`0.72 kg/kWh`), CGWB groundwater stress indices, Uptime Institute Tier CapEx benchmarks, state HT tariffs, and MoEFCC PARIVESH environmental clearance filings."*
