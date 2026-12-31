"""Cross-check of the screening sizes with MicroGridsPy 2.1 (least-cost LP, HiGHS).

Usage:  python mgpy_crosscheck.py CASE [weather_years]      (one case per process)

Same v6 demand, PVGIS weather and budget prices as screen_budget.py. MicroGridsPy is copied to a work
folder and its inputs rewritten there; the installed model is not changed.

How the 20-year economics are represented (six weather years solved as one 52,560-hour model year):
investment inputs are rescaled so the one-year objective is proportional to the 20-year net present cost.
Costs in the output are then recomputed with screen_v6.cost(), so both tools are costed the same way.
"""
import json, os, re, shutil, sys, tempfile, time
from pathlib import Path
import numpy as np
import pandas as pd
import screen_budget as SB

S = SB.S
HERE = Path(__file__).resolve().parent
MGPY = Path.home() / ".venvs" / "MicroGridsPy-2.1" / "Code"
BT, B_ = "LA", S.BAT["LA"]
WORK = Path(tempfile.gettempdir()) / "kijiweni_mgpy"
LOST_COST = 0.0      # EUR per kWh not served; 0 lets the model shed load freely up to the limit
HOOK = None          # optional function(model, series) called after solving

CASES = {   # fix: (PV kW, battery kWh, biogas kW, diesel kW)
    "opt_no_biogas":      dict(nobio=True),
    "opt_all":            dict(),
    "opt_no_biogas_d136": dict(nobio=True, diesel=1.36),
    "opt_all_d136":       dict(diesel=1.36),
    "opt_biogas_half":    dict(bioshare=0.5),
    "fix_60_50_30_30":    dict(fix=(60, 50, 30, 30)),
    "fix_120_300_0_40":   dict(fix=(120, 300, 0, 40)),
}


def work_copy(name, case, nyears):
    work = WORK / f"{name}_{nyears}y"
    if work.exists():
        shutil.rmtree(work)
    shutil.copytree(MGPY / "Model", work / "Model")
    shutil.copytree(MGPY / "Inputs", work / "Inputs")
    hours = 8760 * nyears
    idx = pd.Index(range(1, hours + 1))
    pd.DataFrame({"1": np.tile(S.L0, nyears) * 1000.0}, index=idx).to_csv(work / "Inputs" / "Demand.csv")   # Wh
    pd.DataFrame({"1": S.PV[:nyears].ravel() * 1000.0}, index=idx).to_csv(work / "Inputs" / "RES_Time_Series.csv")

    cs = {**SB.BUDGET_PRICES, "diesel": case.get("diesel", SB.BUDGET_PRICES["diesel"])}
    r = S.R
    k = 1 / (S.AF * (r + 1 / S.YRS))            # PV and gensets (MicroGridsPy gives them a salvage value)
    kb = 1 / (S.AF * (1 + r))                   # battery (no salvage value in MicroGridsPy)
    n = nyears
    eff = B_["rt"] ** 0.5
    scalars = {
        "Periods": hours, "Years": 1, "Step_Duration": 1, "Scenarios": 1,
        "Real_Discount_Rate": r, "Investment_Cost_Limit": 1e12, "Renewable_Penetration": 0.0,
        "Lost_Load_Fraction": S.UNMET_MAX, "Lost_Load_Specific_Cost": LOST_COST / 1000.0, "Solver": 1,
        "Demand_Profile_Generation": 0, "RE_Supply_Calculation": 0, "MILP_Formulation": 0,
        "Battery_Specific_Investment_Cost": (B_["usd"] + B_["el"]) / 1000 * n * kb,
        "Battery_Specific_Electronic_Investment_Cost": B_["el"] / 1000 * n * kb,
        "Battery_Specific_OM_Cost": 0.02 / kb,
        "Battery_Discharge_Battery_Efficiency": eff, "Battery_Charge_Battery_Efficiency": eff,
        "Battery_Depth_of_Discharge": B_["dod"], "Maximum_Battery_Discharge_Time": B_["ct"],
        "Maximum_Battery_Charge_Time": B_["ct"], "Battery_Cycles": B_["cyc"] * n * kb,
        "Generator_Types": 2, "RES_Sources": 1,
    }
    arrays = {
        "RES_Names": ["'Solar PV'"], "RES_Nominal_Capacity": [1000.0], "RES_Inverter_Efficiency": [S.INV],
        "RES_Specific_Investment_Cost": [cs["pv"] / 1000 * n * k], "RES_Specific_OM_Cost": [0.02 / k],
        "RES_Lifetime": [float(S.YRS)], "RES_capacity": [0.0], "RES_years": [0.0], "RES_unit_CO2_emission": [0.0],
        "RES_Colors": ["'FF8800'"],
        "Generator_Names": ["'Diesel'", "'Biogas'"],
        "Generator_Efficiency": [S.GEN_EFF, S.ICE_EFF],
        "Generator_Specific_Investment_Cost": [cs["dsl"] / 1000 * n * k, cs["bio"] / 1000 * n * k],
        "Generator_Specific_OM_Cost": [0.045 / k, 0.045 / k],
        "Generator_Lifetime": [float(S.YRS)] * 2,
        "Fuel_Names": ["'Diesel'", "'Residue'"],
        "Fuel_LHV": [S.LHV_D * 1000, 0.18 * 29 / 3.6 * 1000],          # Wh per litre, Wh per kg residue
        "Fuel_Specific_Start_Cost": [cs["diesel"], cs["feed"] / 1000.0],  # per litre, per kg
        "Fuel_Specific_Cost_Rate": [0.0, 0.0], "Generator_capacity": [0.0, 0.0], "GEN_years": [0.0, 0.0],
        "GEN_unit_CO2_emission": [0.0, 0.0], "FUEL_unit_CO2_emission": [2.68, 0.0],
        "Generator_Min_output": [0.0, 0.0], "Generator_Nominal_Capacity_milp": [5000.0, 5000.0],
        "Generator_pgen": [0.01, 0.01], "Generator_Colors": ["'00509D'", "'3A7D44'"],
    }
    path = work / "Inputs" / "Parameters.dat"
    text = path.read_text(encoding="utf-8", errors="replace")
    for key, val in scalars.items():
        text, hit = re.subn(rf"(param:\s*{key}\s*:=)[^;]*;", rf"\g<1> {val};", text)
        assert hit == 1, key
    for key, vals in arrays.items():
        body = "".join(f"\n{i}\t{v}" for i, v in enumerate(vals, 1))
        text, hit = re.subn(rf"(param:\s*{key}\s*:=)[^;]*;", lambda m: m.group(1) + body + "\n;", text)
        assert hit == 1, key
    path.write_text(text, encoding="utf-8")
    return work, cs


def main(name, nyears):
    case = CASES[name]
    work, cs = work_copy(name, case, nyears)
    os.chdir(work / "Model")
    sys.path.insert(0, str(work / "Model"))
    from pyomo.environ import AbstractModel, Constraint, value
    from pyomo.environ import SolverFactory as RealFactory
    from Model_Creation import Model_Creation
    import Model_Resolution as MR

    class Solver:
        """Adds the project rules to the built instance, then solves with HiGHS."""
        def __init__(self, _name):
            self.options = {}

        def solve(self, m, **_):
            pv = m.RES_Units[1, 1] * 1000.0
            dsl, bio = m.Generator_Nominal_Capacity[1, 1], m.Generator_Nominal_Capacity[1, 2]
            # reliability: at most 1 % unserved in EACH weather year
            def yearly(m, y):
                hours = range((y - 1) * 8760 + 1, y * 8760 + 1)
                return sum(m.Lost_Load[1, 1, t] for t in hours) <= S.UNMET_MAX * float(S.L0.sum()) * 1000
            m.unmet_year = Constraint(range(1, nyears + 1), rule=yearly)
            if "fix" in case:
                P, B, G, D = case["fix"]
                m.RES_Units[1, 1].fix(P)
                m.Battery_Nominal_Capacity[1].fix(B * 1000.0)
                bio.fix(G * 1000.0)
                dsl.fix(D * 1000.0)
            else:                                  # GN 640 of 2025: diesel <= 25 % of installed generation
                m.rule25 = Constraint(expr=dsl <= S.DSL_CAP * (pv + bio + dsl))
            # own renewable rule: MicroGridsPy's Renewable_Penetration counts biogas as non-renewable
            if case.get("maxdsl"):
                demand = float(S.L0.sum()) * 1000 * nyears
                m.maxdsl = Constraint(expr=sum(m.Generator_Energy_Production[1, 1, 1, t] for t in m.periods)
                                      <= case["maxdsl"] * demand * (1 - S.UNMET_MAX))
            if case.get("mindsl"):
                m.mindsl = Constraint(expr=dsl >= case["mindsl"] * 1000.0)
            if case.get("outage"):                 # no biogas for (start day of year, days) in every weather year
                start, days = case["outage"]
                off = [y * 8760 + (start * 24 + h) % 8760 + 1 for y in range(nyears) for h in range(days * 24)]
                m.outage = Constraint(off, rule=lambda m, t: m.Generator_Energy_Production[1, 1, 2, t] == 0)
            if case.get("nobio"):
                bio.fix(0.0)
            if case.get("bioshare"):
                served = float(S.L0.sum()) * 1000 * nyears
                m.bioshare = Constraint(expr=sum(m.Generator_Energy_Production[1, 1, 2, t] for t in m.periods)
                                        >= case["bioshare"] * served * (1 - S.UNMET_MAX))
            opt = RealFactory("appsi_highs")
            opt.options["solver"] = "ipm"
            opt.options["time_limit"] = 3000
            res = opt.solve(m, tee=False)
            print("solver:", res.solver.termination_condition, flush=True)
            assert str(res.solver.termination_condition) == "optimal"
            return res

    MR.SolverFactory = Solver
    t0 = time.time()
    model = AbstractModel()
    Model_Creation(model)
    path = work / "Inputs" / "Parameters.dat"
    # load_from() in Model_Resolution expects results with solutions; appsi already loaded them
    from pyomo.core.base.PyomoModel import ModelSolutions
    ModelSolutions.load_from = lambda self, *a, **k: None
    m = MR.Model_Resolution(model, datapath=str(path))

    H = 8760 * nyears
    def series(expr):
        return np.array([value(expr(t)) for t in range(1, H + 1)]).reshape(nyears, 8760) / 1000.0
    d = series(lambda t: m.Generator_Energy_Production[1, 1, 1, t])
    b = series(lambda t: m.Generator_Energy_Production[1, 1, 2, t])
    out = series(lambda t: m.Battery_Outflow[1, 1, t])
    lost = series(lambda t: m.Lost_Load[1, 1, t])
    curt = series(lambda t: m.Energy_Curtailment[1, 1, t])
    if HOOK:
        HOOK(m, series, dict(diesel=d, biogas=b, discharge=out, unmet=lost, curtailed=curt))
    PV = value(m.RES_Units[1, 1])
    Bk = value(m.Battery_Nominal_Capacity[1]) / 1000.0
    D = value(m.Generator_Nominal_Capacity[1, 1]) / 1000.0
    G = value(m.Generator_Nominal_Capacity[1, 2]) / 1000.0

    sim = dict(unmet=lost.sum(1)[None, :], dsl=d.sum(1)[None, :], bio=b.sum(1)[None, :], curt=curt.sum(1)[None, :],
               thr=out.sum(1)[None, :], hd=(d > 0.05).sum(1)[None, :].astype(float),
               pvg=(PV * S.PV[:nyears].sum(1) * S.INV)[None, :])

    def costed(simulated, P_, B_k, G_, D_):
        arr = [np.array([float(v)]) for v in (P_, B_k, G_, D_)]
        c = S.cost(simulated, S.L0, *arr, BT, cs)
        c = {k: float(v[0]) for k, v in c.items()}
        served = float(S.L0.sum()) * (1 - c["unmet"])
        running = ((c["npc"] - c["capex"]) / S.AF + SB.OPERATORS + SB.NETWORK_ADMIN
                   + (SB.FEED_HANDLER if G_ > 0.5 else 0))
        c.update(PV=float(P_), batt=float(B_k), bio=float(G_), dsl=float(D_), project=SB.project(c["capex"]),
                 running=running, cost_kwh=running / served,
                 biogas_share=float(simulated["bio"].mean() / served))
        return c

    one = lambda *v: [np.array([float(x)]) for x in v]
    rule = S.simulate(S.L0, *one(PV, Bk, G, D), BT)           # same sizes, screening's rule-based dispatch
    nod = S.simulate(S.L0, *one(PV, Bk, 0, D), BT)
    result = dict(case=name, weather_years=nyears, minutes=(time.time() - t0) / 60,
                  mgpy=costed(sim, PV, Bk, G, D), rule_dispatch=costed(rule, PV, Bk, G, D),
                  unmet_if_no_digester_rule=float((nod["unmet"] / S.L0.sum()).max()) if G > 0.5 else None)
    out_dir = HERE / "mgpy_results"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"{name}_{nyears}y.json").write_text(json.dumps(result, indent=1))
    for tag in ("mgpy", "rule_dispatch"):
        c = result[tag]
        print(f"{name} [{tag}] PV {c['PV']:.0f} B {c['batt']:.0f} bio {c['bio']:.0f} dsl {c['dsl']:.0f} | project "
              f"{c['project']:,.0f} run {c['running']:,.0f}/yr {c['cost_kwh']:.3f}/kWh NPC {c['npc']:,.0f} | "
              f"unmet {c['unmet']:.2%} diesel {c['dsl_l']:,.0f} l residue {c['bio_t']:.0f} t biogas {c['biogas_share']:.0%} "
              f"ren {c['ren']:.0%}")
    print(f"no-digester unmet: {result['unmet_if_no_digester_rule']}  | {result['minutes']:.1f} min")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 6)
