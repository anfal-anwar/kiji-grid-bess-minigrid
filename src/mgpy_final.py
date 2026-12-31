"""Final MicroGridsPy runs: improved case +10 % demand.
  python mgpy_final.py fixed   -> chosen design 60/50/35/30, sizes fixed
  python mgpy_final.py free    -> MicroGridsPy chooses sizes, diesel <= 5 % of served energy, diesel set >= 30 kW
"""
import sys
import improved_case as IC
import mgpy_crosscheck as M

M.S.L0 = IC.L * 1.10
M.CASES["final_fixed_60_50_35_30"] = dict(fix=(60, 50, 35, 30))
M.CASES["final_free_95"] = dict(maxdsl=0.05, mindsl=30)
M.main("final_fixed_60_50_35_30" if sys.argv[1] == "fixed" else "final_free_95", 6)
