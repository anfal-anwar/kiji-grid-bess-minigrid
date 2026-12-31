"""MicroGridsPy report runs with the lithium-ion battery.  Run: python mgpy_li_runs.py base|improved|improved10"""
import runpy, sys
import mgpy_crosscheck as M
M.BT, M.B_ = "LI", M.S.BAT["LI"]
runpy.run_path(str(M.HERE / "mgpy_report_runs.py"), run_name="__main__")
