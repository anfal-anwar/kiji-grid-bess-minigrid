"""Final design 60/50/35/30 in MicroGridsPy 2.1 on the three demand cases, keeping inputs and hourly results.
Run:  python mgpy_report_runs.py base|improved|improved10
"""
import json, sys
import numpy as np
import pandas as pd
import improved_case as IC
import mgpy_crosscheck as M

S = M.S
LOADS = {"base": S.L0.copy(), "improved": IC.L.copy(), "improved10": IC.L * 1.10}
case = sys.argv[1]
OUT = M.HERE / "mgpy_report"
S.L0 = LOADS[case]
M.WORK = OUT / "model_runs"
M.CASES[f"report_{case}"] = dict(fix=(60, 50, 35, 30))


def save(m, series, flows):
    charge = series(lambda t: m.Battery_Inflow[1, 1, t])
    soc = series(lambda t: m.Battery_SOC[1, 1, t])
    solar = 60 * S.PV[:6] * S.INV
    load = np.tile(S.L0, (6, 1))
    f = dict(demand=load, solar=solar, **flows, charge=charge, stored=soc)
    gap = (f["solar"] + f["diesel"] + f["biogas"] + f["discharge"] + f["unmet"]) - (load + f["charge"] + f["curtailed"])
    print(f"energy balance check: largest hourly gap {np.abs(gap).max():.4f} kW")
    assert np.abs(gap).max() < 0.05
    df = pd.DataFrame({k: v.ravel() for k, v in f.items()})
    df.insert(0, "hour", np.tile(np.arange(8760), 6))
    df.insert(0, "weather_year", np.repeat(np.arange(2015, 2021), 8760))
    df.round(4).to_csv(OUT / f"hourly_{case}.csv", index=False)


M.HOOK = save
M.LOST_COST = 5.0    # ASSUMPTION: penalty, far above the cost of diesel power, so load is cut only if unavoidable
print(f"case {case}: demand {S.L0.sum() / 1000:.1f} MWh/yr, peak {S.L0.max():.1f} kW, design 60/50/35/30")
M.main(f"report_{case}", 6)
