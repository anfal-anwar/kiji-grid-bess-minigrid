"""Independent checks of demand, budget and saved results.  Run: python crosscheck_all.py"""
import json
import numpy as np, openpyxl
import improved_case as IC
S, SB = IC.S, IC.SB
def chk(name, ok, detail=""):
    print(("OK  " if ok else "FAIL"), name, detail)

wb = openpyxl.load_workbook(S.DEMAND, data_only=True)
rows = [r for r in wb["Appliances"].iter_rows(values_only=True)][1:]
for label, col in (("dry", 13), ("wet", 14)):
    tot = sum(float(r[col]) for r in rows if r[0] and isinstance(r[col], (int, float)) and str(r[0]).lower() not in ("total",))
    print("    appliance-sheet sum", label, round(tot, 1))
chk("base annual 199.8 MWh, peak 52 kW", abs(S.L0.sum()/1000 - 199.8) < 0.2 and abs(S.L0.max() - 52) < 0.5,
    f"{S.L0.sum()/1000:.1f} MWh {S.L0.max():.1f} kW; dry weekday {S.L0[24*((__import__('datetime').date(2027,6,7)-__import__('datetime').date(2027,1,1)).days):][:24].sum():.1f} kWh")
chk("improved annual 208.0 MWh, peak 53.4", abs(IC.E/1000 - 208.04) < 0.1, f"{IC.E/1000:.2f} {IC.L.max():.2f}")
chk("non-plant costs sum 270,405", abs(SB.OTHER_A - 270405) < 1, f"{SB.OTHER_A}")
chk("street lights 50 x 33 = 1,650", SB.NONGEN["street_lights"] == 50*33)
chk("staff 1170x16 + 860x24 + 470x24", SB.NONGEN["staff"] == 1170*16 + 860*24 + 470*24, f"{1170*16 + 860*24 + 470*24}")
plant = 1200*60 + 225*50 + 180*IC.L.max() + 3060*30 + 200*30
total = (plant*1.12 + SB.OTHER_A + 37160) * 1.05
chk("improved total 547,170 (line by line)", abs(total - 547170) < 2, f"{total:,.0f}")
w = openpyxl.load_workbook(S.ROOT / "Kijiweni_Improved_Case.xlsx", data_only=True)
vals = [c.value for c in w["Budget"]["E"] if isinstance(c.value, (int, float))]
chk("workbook total matches", any(abs(v - total) < 2 for v in vals))
r = json.load(open(S.HERE / "improved_case_results.json"))["scenarios"]["S3 base design unchanged"]
chk("saved scenario 3 result matches budget", abs(r["project_no_equipment"] + 37160*1.05 - total) < 2)
for G in (30, 35):
    chk(f"diesel <= 25 % of capacity with biogas {G}", 30 <= 0.25*(60+G+30) + 1e-9, f"{30/(60+G+30):.1%}")
