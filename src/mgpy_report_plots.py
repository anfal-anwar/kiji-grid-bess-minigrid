"""Graphs and summary table from the MicroGridsPy 2.1 report runs.  Run: python mgpy_report_plots.py"""
import datetime as dt, json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import improved_case as IC
S, SB = IC.S, IC.SB
OUT = S.HERE / "mgpy_report"; FIG = OUT / "figures"; FIG.mkdir(exist_ok=True)
CASES = {"base": "Base demand", "improved": "Improved demand", "improved10": "Improved + 10 %"}
COL = dict(solar="#eda100", discharge="#2a78d6", biogas="#008300", diesel="#4a3aa7", unmet="#e34948")
NAME = dict(solar="Solar PV", discharge="Battery discharge", biogas="Biogas", diesel="Diesel", unmet="Demand not met")
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e6e3", "axes.axisbelow": True, "savefig.dpi": 200})
H = {c: pd.read_csv(OUT / f"hourly_{c}.csv") for c in CASES}
R = {c: json.load(open(S.HERE / "mgpy_results" / f"report_{c}_6y.json")) for c in CASES}

def done(fig, name, note="MicroGridsPy 2.1 results, design 60 kW solar, 50 kWh lithium-ion battery, 35 kW biogas, 30 kW diesel (fixed sizes), unmet-demand penalty EUR 5/kWh."):
    fig.text(0.01, 0.005, note, fontsize=8, color="#555555")
    fig.savefig(FIG / name, bbox_inches="tight"); plt.close(fig)

# 1 inputs
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
for (c, lab), col in zip(CASES.items(), ["#2a78d6", "#008300", "#4a3aa7"]):
    d = H[c]; ax[0].plot(d.demand.values.reshape(-1, 24).mean(0), color=col, lw=2, label=lab)
ax[0].set(title="Average daily demand", xlabel="Hour of day", ylabel="kW", ylim=0); ax[0].legend(frameon=False)
pv = (S.PV * S.INV).reshape(-1, 24)
ax[1].fill_between(range(24), np.percentile(pv, 10, 0), np.percentile(pv, 90, 0), color="#eda100", alpha=0.2, label="10th to 90th percentile")
ax[1].plot(pv.mean(0), color="#eda100", lw=2, label="Average")
ax[1].set(title="Solar output per installed kW, 2015-2020", xlabel="Hour of day", ylabel="kW per kWp", ylim=0); ax[1].legend(frameon=False)
fig.tight_layout(rect=(0, 0.03, 1, 1)); done(fig, "1_inputs.png", "Model inputs: project demand cases and PVGIS weather for Kijiweni.")

# 2 dispatch weeks
WEEKS = {"Dry-season week (7-13 June)": dt.date(2027, 6, 7), "Wet-season week (5-11 April)": dt.date(2027, 4, 5)}
for c, lab in CASES.items():
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True)
    for ax, (title, day) in zip(axes, WEEKS.items()):
        s = 5 * 8760 + (day - dt.date(2027, 1, 1)).days * 24
        d = H[c].iloc[s:s + 168]; x = np.arange(168) / 24
        parts = [(d.solar - d.curtailed).clip(lower=0).values, d.biogas.values, d.diesel.values, d.discharge.values, d.unmet.values]
        keys = ["solar", "biogas", "diesel", "discharge", "unmet"]
        ax.stackplot(x, *parts, colors=[COL[k] for k in keys], labels=[NAME[k] for k in keys], step="post", linewidth=0.4, edgecolor="white")
        ax.fill_between(x, -d.charge.values, 0, color=COL["discharge"], alpha=0.35, step="post", label="Battery charging")
        ax.step(x, d.demand.values, where="post", color="#111111", lw=1.4, label="Demand")
        ax.set(title=title, ylabel="kW"); ax.axhline(0, color="#777777", lw=0.8)
    axes[1].set_xlabel("Day of week (1 = Monday)"); axes[1].set_xticks(range(8), [str(i) for i in range(1, 9)])
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.suptitle(f"Hourly dispatch, {lab.lower()}, 2020 weather", y=1.07)
    fig.tight_layout(rect=(0, 0.03, 1, 0.98)); done(fig, f"2_dispatch_{c}.png")

# 3 energy and 4 cost
rows, cost = [], {}
for c, lab in CASES.items():
    d = H[c]; y = d.groupby("weather_year")[["demand", "solar", "curtailed", "biogas", "diesel", "discharge", "unmet"]].sum()
    m = y.mean() / 1000; r = R[c]["mgpy"]; rule = R[c]["rule_dispatch"]
    L = d.demand.values[:8760]
    b = S.BAT["LI"]; cs = SB.BUDGET_PRICES
    inv = dict(pv=cs["pv"] * 60, bat=b["usd"] * 50, el=b["el"] * max(50, L.max()), dsl=cs["dsl"] * 30, bio=cs["bio"] * 35)
    capex = sum(inv.values())
    om = 0.02 * (inv["pv"] + inv["bat"] + inv["el"]) + 0.045 * (inv["dsl"] + inv["bio"])
    fuel = r["dsl_l"] * cs["diesel"]; feed = r["bio_t"] * cs["feed"]
    repl = r["npc"] - capex - (om + fuel + feed) * S.AF
    cost[c] = {"Equipment": capex, "Maintenance": om * S.AF, "Residue": feed * S.AF, "Diesel": fuel * S.AF, "Replacements": repl}
    rows.append({"Case": lab, "Demand MWh/yr": m.demand, "Peak kW": L.max(), "Solar used MWh": m.solar - m.curtailed,
                 "Solar curtailed MWh": m.curtailed, "Biogas MWh": m.biogas, "Diesel MWh": m.diesel,
                 "Diesel litres/yr": r["dsl_l"], "Residue t/yr": r["bio_t"], "Not met, worst year %": r["unmet"] * 100,
                 "Renewable share %": r["ren"] * 100, "20-year plant cost EUR": r["npc"], "Plant cost per kWh EUR": r["lcoe"],
                 "Diesel litres, simple rules": rule["dsl_l"]})
T = pd.DataFrame(rows)
T.round(2).to_csv(OUT / "results_summary.csv", index=False)

fig, ax = plt.subplots(figsize=(8, 4.2)); x = np.arange(3); base = np.zeros(3)
for k, col in (("Solar used MWh", "solar"), ("Biogas MWh", "biogas"), ("Diesel MWh", "diesel")):
    ax.bar(x, T[k], 0.55, bottom=base, color=COL[col], label=NAME[col], edgecolor="white", linewidth=1.5)
    for i, v in enumerate(T[k]):
        if v > 12: ax.text(i, base[i] + v / 2, f"{v:.0f}", ha="center", va="center", color="white" if col != "solar" else "#111111")
    base += T[k].values
for i in range(3):
    ax.text(i, base[i] + 3, f"diesel {T['Diesel MWh'][i]:.1f}", ha="center", fontsize=9)
ax.hlines(T["Demand MWh/yr"], x - 0.32, x + 0.32, color="#111111", lw=1.5, zorder=3, label="Demand")
ax.set(xticks=x, xticklabels=list(CASES.values()), ylabel="MWh per year", title="Annual generation by source (average of 2015-2020)")
ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.09)); ax.set_ylim(0, base.max() * 1.1)
fig.tight_layout(rect=(0, 0.03, 1, 1)); done(fig, "3_energy_mix.png")

C = pd.DataFrame(cost).T
fig, ax = plt.subplots(figsize=(8, 4.2)); base = np.zeros(3)
for k, col in zip(C.columns, ["#5f5f5a", "#b0b0a8", COL["biogas"], COL["diesel"], COL["discharge"]]):
    ax.bar(x, C[k] / 1000, 0.55, bottom=base, color=col, label={"Replacements": "Battery and genset replacement"}.get(k, k), edgecolor="white", linewidth=1.5); base += C[k].values / 1000
for i in range(3):
    ax.text(i, base[i] + 6, f"EUR {base[i]:.0f}k", ha="center")
ax.set(xticks=x, xticklabels=list(CASES.values()), ylabel="EUR thousand, discounted", ylim=(0, base.max() * 1.12),
       title="20-year plant cost (project cost formulas)")
ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.09))
fig.tight_layout(rect=(0, 0.03, 1, 1)); done(fig, "4_cost.png", "Energy from MicroGridsPy 2.1; costs from the project's own formulas, 7.4 %, 20 years. Excludes buildings, network and staff.")
(C / 1).round(0).to_csv(OUT / "cost_breakdown.csv")
print(T.round(1).T.to_string()); print(C.round(0).to_string())
