"""Effect of a larger battery on design 60/B/35/30, improved case +10 % demand.  Run: python battery_size_test.py"""
import datetime as dt, json, math
import numpy as np
import improved_case as IC
S, SB = IC.S, IC.SB
L = IC.L * 1.10; b = S.BAT["LA"]
B = np.array([50.0, 100.0, 150.0, 200.0]); P, G, D = 60.0, 35.0, 30.0

def unmet(f):
    Y = S.PV.shape[0]; n = len(B); eff = math.sqrt(b["rt"]); Bc = B[:, None]
    smin = (1 - b["dod"]) * Bc; pmax = Bc / b["ct"]; soc = np.repeat(Bc, Y, 1); un = np.zeros((n, Y))
    for t in range(8760):
        net = np.broadcast_to(P * S.PV[:, t] * S.INV - L[t], (n, Y))
        sur, need = np.maximum(net, 0), np.maximum(-net, 0)
        ch = np.maximum(np.minimum(np.minimum(sur, pmax), (Bc - soc) / eff), 0); soc = soc + ch * eff
        dis = np.minimum(np.minimum(need, pmax), np.maximum((soc - smin) * eff, 0)); soc = soc - dis / eff
        need = need - dis
        need = need - np.minimum(need, G * f[t]); need = need - np.minimum(need, D)
        un += need
    return un.max(1) / L.sum()

one = np.ones(8760)
normal, half, year = unmet(one), unmet(one * 0.5), unmet(one * 0)
three = np.zeros(len(B))
for m in range(1, 13):
    s = (dt.date(2027, m, 1) - dt.date(2027, 1, 1)).days * 24
    f = one.copy(); f[np.arange(s, s + 91 * 24) % 8760] = 0
    three = np.maximum(three, unmet(f))
a = (np.full(4, P), B, np.full(4, G), np.full(4, D))
c = S.cost(S.simulate(L, *a, "LA"), L, *a, "LA", SB.BUDGET_PRICES)
out = []
for i in range(4):
    r = dict(batt=B[i], project=SB.project(c["capex"][i]) + 37160 * 1.05, npc=c["npc"][i], diesel_l=c["dsl_l"][i],
             life_years=c["life_b"][i], unmet_normal=normal[i], unmet_bad_harvest=half[i], unmet_3_months=three[i], unmet_year=year[i])
    out.append({k: float(v) for k, v in r.items()}); print({k: round(v, 4) for k, v in out[-1].items()})
json.dump(out, open(S.HERE / "battery_size_results.json", "w"), indent=1)
