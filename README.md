# KIJI-GRID — Hybrid Renewable & BESS Mini-Grid (Kijiweni, Tanzania)

End-to-end engineering design, **MicroGridsPy 2.1** techno-economic sizing, Project Cycle Management (PCM), and sensitivity analysis for a **hybrid renewable mini-grid** serving **Kijiweni, Tanzania** — developed at **Politecnico di Milano** (*Engineering and Cooperation for Development*, UNESCO Chair track, 2026).

---

## Key Technical Highlights

| Metric | Value |
| :--- | :--- |
| **Generation & Storage Sizing** | **60 kW PV** · **50 kWh LFP Battery (BESS)** · **35 kW Biogas** · **30 kW Diesel backup** |
| **Solar Resource Data** | **PVGIS v5.3** hourly irradiance telemetry |
| **Reliability** | **0% unmet demand** |
| **Renewable Share** | **97–99%** |
| **Emissions Avoided** | **~165–170 t CO₂ / year** |
| **Total 24-Month Budget** | **EUR 686,913** |
| **Tariff Design** | 3-tier prepaid tariff grounded in EUAC + demand-growth & feedstock stress tests |
| **SDG Impact Score** | **0.23 → 0.73** across a 5-pillar sustainability evaluation |

---

## Key Visualizations

### Optimal Dispatch (Improved Case)
![Optimal dispatch](figures/2_dispatch_improved.png)

### Renewable Energy Mix
![Energy mix](figures/3_energy_mix.png)

### Cost Breakdown
![Cost breakdown](figures/4_cost.png)

---

## Repository Structure

```text
kiji-grid-bess-minigrid/
├── docs/
│   ├── Kijiweni_Report_Group3Alpha_v2.pdf         # Full engineering & PCM proposal report
│   ├── Kijiweni_Presentation_Group3Alpha_v2.pptx  # Final presentation deck
│   └── Kijiweni_Project_Workbook.xlsx             # Integrated demand, budget, Gantt & tariff model
├── src/
│   ├── mgpy_final.py                              # Final MicroGridsPy 2.1 run orchestration
│   ├── mgpy_li_runs.py                            # LFP battery scenario runs
│   ├── mgpy_crosscheck.py                         # Cross-check & verification script
│   ├── mgpy_report_runs.py / mgpy_report_plots.py # Reporting & figure generation
│   ├── final_study_li.py                          # Final lithium-ion study pipeline
│   ├── battery_size_test.py                       # BESS capacity sensitivity
│   ├── demand_growth_sensitivity.py               # Load growth stress test
│   ├── feedstock_sensitivity.py                   # Biogas feedstock sensitivity
│   ├── renewable_share.py                         # Renewable fraction calculator
│   └── analysis.py / crosscheck_all.py            # Summary & QA checks
├── results/                                       # Saved JSON/CSV simulation summaries
├── figures/                                       # Dispatch, inputs, mix & cost charts
├── .gitignore
├── LICENSE                                        # MIT License
└── README.md
```

---

## Attribution & Notes

- Developed as a 5-student course project (**Group 3 Alpha**) at **Politecnico di Milano** (*Engineering and Cooperation for Development*, UNESCO Chair).
- Sizing performed using the open-source [**MicroGridsPy**](https://github.com/SESAM-Polimi/MicroGridsPy) framework (Politecnico di Milano / SESAM). Upstream framework code is not duplicated in this repository.
- Internal course templates, drafts, and private working notes are excluded.

## Author

**Muhammed Anfal Anwarudeen** — MSc Energy Engineering, Politecnico di Milano  
LinkedIn: [linkedin.com/in/a-muhd-anfal](https://www.linkedin.com/in/a-muhd-anfal)
