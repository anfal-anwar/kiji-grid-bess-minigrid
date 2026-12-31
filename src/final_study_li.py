"""Improved case +10 % demand: designs with 30 and 35 kW biogas, plus all stress tests.  Run: python final_study.py"""
import datetime as dt, json, math
import numpy as np, openpyxl
import improved_case as IC
S, SB = IC.S, IC.SB
L = IC.L * 1.10
b = S.BAT["LI"]; PVall = S.PV.copy(); EQ = 37160 * 1.05

def cost_of(load, P, Bk, G, D, bt="LI", diesel=1.10):
    a = [np.array([float(v)]) for v in (P, Bk, G, D)]
    c = S.cost(S.simulate(load, *a, bt), load, *a, bt, {**SB.BUDGET_PRICES, "diesel": diesel})
    return {k: float(v[0]) for k, v in c.items()}

def feed(load, G, cap_factor=1.0, days=0):
    """Biogas capacity varies by hour; returns worst outage start month if days>0."""
    def run(gcap):
        Y = S.PV.shape[0]; eff = math.sqrt(b["rt"]); B = 50.0; smin = (1 - b["dod"]) * B; pmax = B / b["ct"]
        soc = np.full(Y, B); un = np.zeros(Y); ds = np.zeros(Y); bi = np.zeros(Y)
        for t in range(8760):
            net = 60 * S.PV[:, t] * S.INV - load[t]
            sur, need = np.maximum(net, 0), np.maximum(-net, 0)
            ch = np.maximum(np.minimum(np.minimum(sur, pmax), (B - soc) / eff), 0); soc = soc + ch * eff
            dis = np.minimum(np.minimum(need, pmax), np.maximum((soc - smin) * eff, 0)); soc = soc - dis / eff
            need = need - dis
            g = np.minimum(need, gcap[t]); bi += g; need -= g
            g = np.minimum(need, 30.0); ds += g; need -= g
            un += need
        return dict(unmet=float(un.max() / load.sum()), diesel_l=float(ds.mean() / (S.LHV_D * S.GEN_EFF)),
                    residue_t=float(bi.mean() / S.BIO_KWH_PER_KG / 1000))
    cap = np.full(8760, G * cap_factor)
    if not days:
        return run(cap)
    out = []
    for m in range(1, 13):
        s = (dt.date(2027, m, 1) - dt.date(2027, 1, 1)).days * 24
        c = cap.copy(); c[np.arange(s, s + days * 24) % 8760] = 0
        out.append(run(c))
    return max(out, key=lambda r: r["unmet"])

rows = [r for r in openpyxl.load_workbook(S.DEMAND, data_only=True)["Appliances"].iter_rows(values_only=True) if r[0] == "Household group 3"]
prof = {}
for season, col in (("dry", 13), ("wet", 14)):
    p = np.zeros(24)
    for r in rows:
        on = np.array(r[16:40], float); p += float(r[col]) * on / on.sum()
    prof[season] = p
G3 = 1.10 * np.concatenate([prof["wet" if (d.month in (3, 4, 5, 11, 12) or (d.month == 1 and d.day <= 15)) else "dry"]
                            for d in (dt.date(2027, 1, 1) + dt.timedelta(i) for i in range(365))])

def rooftop(G, kwp):
    a = [np.array([float(v)]) for v in (60, 50, G, 30)]
    parts = []
    for y in range(PVall.shape[0]):
        S.PV = PVall[y:y + 1]
        parts.append(S.simulate(L - kwp * PVall[y] * S.INV, *a, "LI"))
    S.PV = PVall
    sim = {k: np.concatenate([p[k] for p in parts], axis=1) for k in parts[0]}
    c = S.cost(sim, L - kwp * PVall.mean(0) * S.INV, *a, "LI", SB.BUDGET_PRICES)
    return float(c["npc"][0]), kwp / 0.3 * 600 + 0.02 * kwp * 1500 * S.AF

out = dict(annual_MWh=L.sum() / 1000, peak_kW=L.max(), designs={})
for G in (30, 35):
    c = cost_of(L, 60, 50, G, 30)
    run = (c["npc"] - c["capex"]) / S.AF + SB.OPERATORS + SB.NETWORK_ADMIN + SB.FEED_HANDLER
    d = dict(project=SB.project(c["capex"]) + EQ, npc=c["npc"], running=run, renewable=c["ren"], unmet=c["unmet"],
             diesel_l=c["dsl_l"], residue_t=c["bio_t"],
             npc_diesel136=cost_of(L, 60, 50, G, 30, diesel=1.36)["npc"],
             lead_acid_50kWh_npc=cost_of(L, 60, 50, G, 30, "LA")["npc"])
    d["bad_harvest_half"] = feed(L, G, 0.5)
    d["no_biogas_1_month"] = feed(L, G, days=30)
    d["no_biogas_3_months"] = feed(L, G, days=91)
    d["no_biogas_all_year"] = feed(L, G, 0.0)
    for name, kwp in (("rooftop_13_homes", 3.9), ("rooftop_50_homes", 15.0)):
        npc, roof = rooftop(G, kwp)
        d[name] = dict(saving=c["npc"] - npc, panels_cost=roof, net_extra=roof - (c["npc"] - npc))
    out["designs"][f"biogas {G} kW"] = d
for g in (20, 30):
    for G in (30, 35):
        c = cost_of(IC.L * (1 + g / 100), 60, 50, G, 30)
        out.setdefault("growth_tests", {})[f"+{g}% biogas {G}"] = dict(unmet=c["unmet"], diesel_l=c["dsl_l"],
            residue_t=c["bio_t"], renewable=c["ren"], project=SB.project(c["capex"]) + EQ)
json.dump(out, open(S.HERE / "final_study_li_results.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=lambda v: round(float(v), 4)))
