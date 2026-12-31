"""Sensitivity: loss of biogas feedstock (store fire or bad harvest), design 60/50/30/30, improved demand.
Same hourly rules as screen_v6 (lead-acid), with a biogas capacity that varies by hour.  Run: python feedstock_sensitivity.py
"""
import datetime as dt, json, math
import numpy as np
import improved_case as IC
S, SB = IC.S, IC.SB
L, b = IC.L, S.BAT["LA"]
P, B, G, D = 60.0, 50.0, 30.0, 30.0

def run(gcap):
    Y = S.PV.shape[0]; eff = math.sqrt(b["rt"]); smin = (1 - b["dod"]) * B; pmax = B / b["ct"]
    soc = np.full(Y, B); Z = lambda: np.zeros((Y, 8760))
    unmet, dsl, bio = Z(), Z(), Z()
    for t in range(8760):
        net = P * S.PV[:, t] * S.INV - L[t]
        sur, need = np.maximum(net, 0), np.maximum(-net, 0)
        ch = np.maximum(np.minimum(np.minimum(sur, pmax), (B - soc) / eff), 0); soc = soc + ch * eff
        dis = np.minimum(np.minimum(need, pmax), np.maximum((soc - smin) * eff, 0)); soc = soc - dis / eff
        need = need - dis
        g = np.minimum(need, gcap[t]); bio[:, t] = g; need = need - g
        g = np.minimum(need, D); dsl[:, t] = g; need = need - g
        unmet[:, t] = need
    return unmet, dsl, bio

def summary(label, gcap, window=None):
    unmet, dsl, bio = run(gcap)
    out = dict(case=label, unmet_year=float(unmet.sum(1).max() / L.sum()),
               diesel_l=float(dsl.sum(1).mean() / (S.LHV_D * S.GEN_EFF)),
               residue_t=float(bio.sum(1).mean() / S.BIO_KWH_PER_KG / 1000))
    if window is not None:
        out["unmet_during_outage"] = float(unmet[:, window].sum(1).max() / L[window].sum())
    return out

full = np.full(8760, G)
res = [summary("normal", full), summary("bad harvest: biogas limited to 15 kW all year", full * 0.5)]
starts = [(dt.date(2027, m, 1) - dt.date(2027, 1, 1)).days * 24 for m in range(1, 13)]
for label, days in (("store fire: no biogas for 1 month", 30), ("store fire: no biogas for 3 months", 91)):
    cases = []
    for s in starts:
        win = np.arange(s, s + days * 24) % 8760
        cap = full.copy(); cap[win] = 0
        cases.append(summary(label, cap, win))
    res.append(max(cases, key=lambda c: c["unmet_year"]))       # worst starting month
res.append(summary("total failure: no biogas all year", full * 0, np.arange(8760)))
base = res[0]
for r in res:
    r["extra_fuel_cost_eur"] = (r["diesel_l"] - base["diesel_l"]) * 1.10 - (base["residue_t"] - r["residue_t"]) * 90
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
json.dump(res, open(S.HERE / "feedstock_sensitivity_results.json", "w"), indent=1)
