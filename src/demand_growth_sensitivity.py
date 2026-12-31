"""Sensitivity: flat hourly demand increase on top of the improved case, design 60/50/30/30 unchanged.
Run:  python demand_growth_sensitivity.py
"""
import json
import numpy as np
import improved_case as IC
S, SB = IC.S, IC.SB
a = [np.array([float(v)]) for v in (60, 50, 30, 30)]
out = []
for g in (0, 5, 10, 20, 30):
    L = IC.L * (1 + g / 100)
    c = S.cost(S.simulate(L, *a, "LA"), L, *a, "LA", SB.BUDGET_PRICES)
    nod = S.simulate(L, a[0], a[1], 0 * a[2], a[3], "LA")["unmet"].max() / L.sum()
    run = (c["npc"][0] - c["capex"][0]) / S.AF + SB.OPERATORS + SB.NETWORK_ADMIN + SB.FEED_HANDLER
    r = dict(increase_pct=g, annual_MWh=L.sum() / 1000, peak_kW=L.max(),
             project=SB.project(c["capex"][0]) + 37160 * 1.05, running=run, npc=c["npc"][0],
             diesel_l=c["dsl_l"][0], residue_t=c["bio_t"][0], unmet=c["unmet"][0], unmet_no_digester=nod)
    r = {k: float(v) for k, v in r.items()}
    out.append(r)
    print({k: round(v, 3) for k, v in r.items()})
json.dump(out, open(S.HERE / "demand_growth_results.json", "w"), indent=1)
