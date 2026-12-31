import pickle, copy, json
import numpy as np
import supply_model as S

def load(key, bt, sc=100): return pickle.load(open(f"sim_{key}_{bt}_{sc}.pkl", "rb"))
def cs_with(**kw):
    c = copy.deepcopy(S.BASE)
    for k, v in kw.items():
        if k in ("bat", "el"): c[k].update(v)
        else: c[k] = v
    return c
def fmt(v, d):
    if v is None: return "infeasible"
    return (f"PV {v['PV']:5.0f} kW | batt {v['Batt']:5.0f} kWh | bio {v['Bio']:4.0f} kW | dsl {v['Dsl']:4.0f} kW | capex {v['capex']/1e3:5.0f}k | NPC {v['npc']/1e3:5.0f}k | "
            f"LCOE {v['lcoe']:.3f} | RE {v['re']:.0%} | unmet(worst yr) {v['unmet']:.2%} | curt {v['curt']:.0%}")
out = {}
cases = {"low": "kl", "central": "kc", "high": "kh"}
base = S.BASE
print("=== BASE COST SET: ", {k: base[k] for k in ("pv", "bat", "el", "diesel_price", "feed")})
for name, key in cases.items():
    C = load(key, "LA"); L = C["L"]
    print(f"\n##### {name.upper()} : {L.sum()/365:.0f} kWh/day, {L.sum()/1e3:.0f} MWh/yr, peak {L.max():.0f} kW")
    d = S.diesel_only(L, base); print(f"O1 Diesel only (N+1: 2 x {d['Cg']/2:.0f} kW)      | capex {d['capex']/1e3:5.0f}k | NPC {d['npc']/1e3:5.0f}k | LCOE {d['lcoe']:.3f} | RE 0% | diesel {d['dsl_l']:.0f} l/yr")
    out[name] = {"O1": d}
    res = S.evaluate(C, base)
    for k, v in res.items():
        print(f"{k:50s} {fmt(v,name)}"); out[name][k] = v
    CL = load(key, "LI"); resl = S.evaluate(CL, base)
    for k in ("O2 PV+battery, no genset (<=1% unserved)", "O3 PV+battery+diesel, least cost", "O3b  ... renewable share >= 80%", "O4 PV+battery+biomass+diesel backup, least cost"):
        print(f"  [Li-ion] {k:42s} {fmt(resl[k],name)}"); out[name]["LI|" + k] = resl[k]

# sensitivities on central (LA battery)
C = load("kc", "LA"); L = C["L"]; CL = load("kc", "LI"); C90 = load("kc", "LA", 90)
keys = ["O3 PV+battery+diesel, least cost", "O3b  ... renewable share >= 80%", "O3c  ... diesel <= 25% of capacity", "O4 PV+battery+biomass+diesel backup, least cost", "O4a  ... diesel <= 25% of capacity", "O2 PV+battery, no genset (<=1% unserved)"]
sens = {
    "base": (cs_with(), C),
    "diesel 0.80 $/l": (cs_with(diesel_price=0.80), C),
    "diesel 1.50 $/l": (cs_with(diesel_price=1.50), C),
    "diesel 2.00 $/l": (cs_with(diesel_price=2.00), C),
    "diesel fuel +25% (part load)": (cs_with(fuel_factor=1.25), C),
    "diesel O&M +0.03 $/kWh": (cs_with(dsl_vom=0.03), C),
    "PV 600 $/kW": (cs_with(pv=600.0), C),
    "PV 2000 $/kW": (cs_with(pv=2000.0), C),
    "PV 3000 $/kW (Annex D top)": (cs_with(pv=3000.0), C),
    "battery LA 100 $/kWh (+180 el)": (cs_with(bat={"LA": 100.0}), C),
    "battery LA 350 $/kWh (+180 el)": (cs_with(bat={"LA": 350.0}), C),
    "biomass 50 $/t": (cs_with(feed=50.0), C),
    "biomass 150 $/t": (cs_with(feed=150.0), C),
    "biomass 250 $/t": (cs_with(feed=250.0), C),
    "biogas set 2000 $/kW (digester etc.)": (cs_with(bio=2000.0), C),
    "discount rate 10%": (cs_with(r=0.10), C),
    "PV yield -10%": (cs_with(), C90),
}
print("\n##### SENSITIVITIES (central demand), LCOE $/kWh and chosen sizes")
sres = {}
for tag, (cs, CC) in sens.items():
    d1 = S.diesel_only(L, cs); r = S.evaluate(CC, cs); sres[tag] = {"O1": d1["lcoe"]}
    row = f"{tag:38s} O1 {d1['lcoe']:.3f} |"
    best = ("O1", d1["lcoe"])
    for k in keys:
        v = r[k]; short = k.split()[0] if not k.startswith("O3") and not k.startswith("O4") else k.split("  ")[0].split(" PV")[0]
        row += f" {k[:4].strip()}{'' if v is None else ''}:{('n/a' if v is None else format(v['lcoe'],'.3f'))}"
        sres[tag][k] = None if v is None else dict(lcoe=v["lcoe"], PV=v["PV"], Batt=v["Batt"], Bio=v["Bio"], Dsl=v["Dsl"], re=v["re"], capex=v["capex"])
        if v is not None and v["lcoe"] < best[1]: best = (k[:4].strip(), v["lcoe"])
    print(row, "| cheapest:", best[0])
json.dump({"main": {n: {k: (None if v is None else {a: (float(b) if not isinstance(b, str) else b) for a, b in v.items()}) for k, v in d.items()} for n, d in out.items()}, "sens": sres}, open("supply_results.json", "w"), indent=1, default=float)
print("saved")
