"""Cheapest design (lowest 20-year cost) reaching a target renewable share, on the improved case and with demand growth.
Rules: <=1 % unmet, diesel <=25 % of installed generation, at least 30 kW diesel kept as backup.
Run:  python renewable_share.py
"""
import itertools, json
import numpy as np
import improved_case as IC
S, SB = IC.S, IC.SB
grid = np.array(list(itertools.product([60,70,80,90,100,110,120,140,160], [50,75,100,150,200,250,300,400],
                                       [30,35,40,45,50], [30,40,50])), float)
P, B, G, D = grid.T
legal = D <= S.DSL_CAP * (P + G + D) + 1e-9
out = []
for growth in (0, 10, 20, 30):
    L = IC.L * (1 + growth / 100)
    sim = S.simulate(L, P, B, G, D, "LA"); c = S.cost(sim, L, P, B, G, D, "LA", SB.BUDGET_PRICES)
    for target in (0.92, 0.95, 0.98):
        ok = legal & (c["unmet"] <= S.UNMET_MAX) & (c["ren"] >= target)
        if not ok.any():
            print(growth, target, "none"); continue
        k = int(np.where(ok, c["npc"], np.inf).argmin())
        nod = S.simulate(L, P[k:k+1], B[k:k+1], 0 * G[k:k+1], D[k:k+1], "LA")["unmet"].max() / L.sum()
        run = (c["npc"][k] - c["capex"][k]) / S.AF + SB.OPERATORS + SB.NETWORK_ADMIN + SB.FEED_HANDLER
        r = dict(growth_pct=growth, target=target, PV=P[k], batt=B[k], bio=G[k], dsl=D[k],
                 project=SB.project(c["capex"][k]) + 37160 * 1.05, running=run, npc=c["npc"][k], ren=c["ren"][k],
                 diesel_l=c["dsl_l"][k], residue_t=c["bio_t"][k], unmet=c["unmet"][k], unmet_no_digester=nod)
        r = {a: float(b) for a, b in r.items()}
        out.append(r); print({a: round(b, 3) for a, b in r.items()})
json.dump(out, open(S.HERE / "renewable_share_results.json", "w"), indent=1)

# same targets for the improved case, but biogas held at 30 kW (more solar and battery instead)
sim = S.simulate(IC.L, P, B, G, D, "LA"); c = S.cost(sim, IC.L, P, B, G, D, "LA", SB.BUDGET_PRICES)
for target in (0.95, 0.98):
    ok = legal & (G == 30) & (c["unmet"] <= S.UNMET_MAX) & (c["ren"] >= target)
    if not ok.any():
        print("solar route", target, "none in grid"); continue
    k = int(np.where(ok, c["npc"], np.inf).argmin())
    print("solar route", target, P[k], B[k], G[k], D[k], round(SB.project(c["capex"][k]) + 37160 * 1.05), round(c["npc"][k]), round(c["ren"][k], 3), round(c["dsl_l"][k]))
