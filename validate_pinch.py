"""Independent Python cross-check of pinch_analysis.xlsx.

Reads the inputs straight from the workbook's Inputs sheet, recomputes the
full pinch analysis from first principles in Python (problem-table algorithm,
composite curves, network matches, savings), recalculates the workbook with
LibreOffice, and compares every key value:
  (a) each Excel value against the Python reference (tolerance 2% relative,
      1.5 C absolute on pinch temperatures);
  (b) each Excel PASS/FAIL/FLAG verdict against the Python verdict;
  (c) the Results sheet headline values and the network matches.
Report source: CENG 124B final report, Group B07, SPR 2026 — Tables 1-4
(stream tables, pp.10-11), Table 5 (Unit Operations Summary, p.12),
PFD Figure 1 (p.7). Property sources are listed in the README.

Usage:  python3 validate_pinch.py [path/to/pinch_analysis.xlsx]
"""
import os
import subprocess
import sys
import tempfile

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
XLSX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "pinch_analysis.xlsx")

# ------------------------------------------------------------------ inputs
wb_in = openpyxl.load_workbook(XLSX, data_only=False)
inp = wb_in["Inputs"]
HOURS = inp["D4"].value
DTMIN = inp["D5"].value
LPC_GROSS = inp["D6"].value
REACT_T5 = inp["D7"].value

streams = []
for row in range(11, 23):
    sid = inp.cell(row=row, column=1).value
    streams.append({
        "id": sid,
        "name": inp.cell(row=row, column=2).value,
        "type": inp.cell(row=row, column=3).value,
        "Ts": inp.cell(row=row, column=4).value,
        "Tt": inp.cell(row=row, column=5).value,
        "m": inp.cell(row=row, column=6).value,
        "cp": inp.cell(row=row, column=7).value,
        "iso": inp.cell(row=row, column=10).value,
        "inc": inp.cell(row=row, column=11).value,
    })
by_id = {s["id"]: s for s in streams}

# CP and duty from the typed inputs (kgs = MT/yr / hours / 3.6)
for s in streams:
    if s["m"] is not None and s["cp"] is not None:
        s["CP"] = s["m"] / (HOURS * 3.6) * s["cp"]
    else:
        s["CP"] = 0.0
    if s["id"] == "H3":
        s["duty"] = None  # reactor Table 5 duty + C4 duty, set below
    elif s["iso"] is not None:
        s["duty"] = s["iso"]
    else:
        s["duty"] = s["CP"] * abs(s["Ts"] - s["Tt"])
by_id["H3"]["duty"] = REACT_T5 + by_id["C4"]["duty"]
# C1's duty is read from the typed iso. input (J18), like every other
# isothermal stream: the unified energy-balance value 18,233 kW (Ella,
# 2026-12-02). It is NOT derived from the Table 5 gross here; the Table 5
# net (gross minus C3) is only the Check 1 reference value below.

TOT_HOT = sum(s["duty"] for s in streams if s["type"] == "Hot")
TOT_COLD = sum(s["duty"] for s in streams if s["type"] == "Cold")
CUR_HOT = LPC_GROSS + by_id["C2"]["duty"]
CUR_COLD = TOT_HOT - by_id["H3"]["duty"] + REACT_T5


def problem_table(streams, dtmin):
    """Exact sorted-interval problem table (Linnhoff)."""
    half = dtmin / 2.0
    inc = [s for s in streams if s["inc"] == "Yes"]
    T = []
    for s in inc:
        if s["type"] == "Hot":
            T.append(s["Ts"] - half); T.append(s["Tt"] - half)
        else:
            T.append(s["Ts"] + half); T.append(s["Tt"] + half)
    D = sorted(set(T), reverse=True)
    N = len(D)
    R = [0.0] * N
    # R0: cold isothermal duty at the top boundary
    for s in inc:
        if s["type"] == "Cold" and s["Ts"] == s["Tt"]:
            Ts = s["Ts"] + half
            if abs(Ts - D[0]) < 1e-9:
                R[0] -= s["duty"]
    for j in range(N - 1):
        top, bot = D[j], D[j + 1]
        dt = top - bot
        hcp = ccp = 0.0
        hiso = ciso = 0.0
        if dt > 0:
            for s in inc:
                if s["type"] == "Hot":
                    Ts, Tt = s["Ts"] - half, s["Tt"] - half
                else:
                    Ts, Tt = s["Ts"] + half, s["Tt"] + half
                if s["Ts"] == s["Tt"]:
                    if s["type"] == "Hot" and abs(Ts - top) < 1e-9:
                        hiso += s["duty"]
                    if s["type"] == "Cold" and abs(Ts - bot) < 1e-9:
                        ciso += s["duty"]
                else:
                    if s["type"] == "Hot" and Ts >= top and Tt <= bot:
                        hcp += s["CP"]
                    if s["type"] == "Cold" and Tt >= top and Ts <= bot:
                        ccp += s["CP"]
        R[j + 1] = R[j] + (hcp - ccp) * dt + hiso - ciso
    Qhmin = max(0.0, -min(R))
    p = R.index(min(R))
    pinch_shifted = D[p]
    hot_iso_bot = 0.0
    for s in inc:
        if s["type"] == "Hot" and s["Ts"] == s["Tt"]:
            if abs((s["Ts"] - half) - D[-1]) < 1e-9:
                hot_iso_bot += s["duty"]
    Qcmin = R[-1] + Qhmin + hot_iso_bot
    # composite curves: cumulative hot / cold duty above each boundary
    Hh = [0.0] * N
    Hc = [0.0] * N
    for j in range(1, N):
        top, bot = D[j - 1], D[j]
        dt = top - bot
        hcp = ccp = 0.0
        hiso = ciso = 0.0
        for s in inc:
            if s["type"] == "Hot":
                Ts, Tt = s["Ts"] - half, s["Tt"] - half
            else:
                Ts, Tt = s["Ts"] + half, s["Tt"] + half
            if s["Ts"] == s["Tt"]:
                if s["type"] == "Hot" and abs(Ts - top) < 1e-9:
                    hiso += s["duty"]
                if s["type"] == "Cold" and abs(Ts - bot) < 1e-9:
                    ciso += s["duty"]
            else:
                if s["type"] == "Hot" and Ts >= top and Tt <= bot:
                    hcp += s["CP"]
                if s["type"] == "Cold" and Tt >= top and Ts <= bot:
                    ccp += s["CP"]
        Hh[j] = Hh[j - 1] + hcp * dt + hiso
        Hc[j] = Hc[j - 1] + ccp * dt + ciso
    return {"Qhmin": Qhmin, "Qcmin": Qcmin, "pinch_shifted": pinch_shifted,
            "pinch_hot": pinch_shifted + half, "pinch_cold": pinch_shifted - half,
            "D": D, "R": R, "Hh": Hh, "Hc": Hc}


REF = {dt: problem_table(streams, dt) for dt in (5.0, 10.0, 15.0, 20.0)}
BASE = REF[10.0]

# network matches (base case)
m1 = by_id["C3"]["duty"]
m2 = max(0.0, by_id["H1"]["CP"] * (by_id["H1"]["Ts"] - BASE["pinch_hot"]))
m3 = by_id["H3"]["duty"]
m4 = min(by_id["H2"]["duty"], by_id["C4"]["duty"],
         max(0.0, by_id["C4"]["CP"] * ((by_id["H2"]["Ts"] - DTMIN) - by_id["C4"]["Ts"])))
m5 = by_id["C5"]["duty"]
MATCHES = [m1, m2, m3, m4, m5]

# minimum number of exchanger units (streams crossing the pinch count twice;
# a cold isothermal stream exactly at the pinch counts above only, a hot one below only)
ps = BASE["pinch_shifted"]
n_above = sum(1 for s in streams if s["inc"] == "Yes" and s["type"] == "Hot"
              and (s["Ts"] - DTMIN / 2) > ps + 1e-9)
n_above += sum(1 for s in streams if s["inc"] == "Yes" and s["type"] == "Cold"
               and (s["Tt"] + DTMIN / 2) >= ps - 1e-9)
n_below = sum(1 for s in streams if s["inc"] == "Yes" and s["type"] == "Hot"
              and (s["Tt"] - DTMIN / 2) <= ps + 1e-9)
n_below += sum(1 for s in streams if s["inc"] == "Yes" and s["type"] == "Cold"
               and (s["Ts"] + DTMIN / 2) < ps - 1e-9)
N_MIN = n_above + n_below

# ------------------------------------------- recalculate workbook (LibreOffice)
tmpdir = tempfile.mkdtemp(prefix="pinch_recalc_")
profile = os.path.join(tmpdir, "lo_profile")
cmd = ["soffice", "--headless", "--norestore",
       "-env:UserInstallation=file://%s" % profile,
       "--convert-to", "xlsx", "--outdir", tmpdir, XLSX]
r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
recalc = os.path.join(tmpdir, os.path.basename(XLSX))
if r.returncode != 0 or not os.path.exists(recalc):
    print("ERROR: LibreOffice recalculation failed")
    print(r.stdout[-2000:])
    print(r.stderr[-2000:])
    sys.exit(2)
wb_xl = openpyxl.load_workbook(recalc, data_only=True)
xi = wb_xl["Inputs"]
xc = wb_xl["Calculations"]
xr = wb_xl["Results"]
xw = wb_xl["Worked example"]

# ------------------------------------------- compare
passed = failed = 0
fails = []


def close(a, b, rel=0.02, abs_tol=0.0):
    if a is None or b is None:
        return False
    return abs(a - b) <= max(rel * abs(b), abs_tol)


def check(label, xl, ref, rel=0.02, abs_tol=0.0):
    global passed, failed
    if close(xl, ref, rel, abs_tol):
        passed += 1
    else:
        failed += 1
        fails.append("%s: Excel %.4g vs Python %.4g" % (label, xl, ref))


def check_text(label, xl, ref):
    global passed, failed
    if xl == ref:
        passed += 1
    else:
        failed += 1
        fails.append("%s: Excel %r vs Python %r" % (label, xl, ref))


# Inputs: CP, duty, totals, current utility, checks
for i, s in enumerate(streams):
    row = 11 + i
    check("CP %s" % s["id"], xi.cell(row=row, column=8).value, s["CP"], rel=0.01)
    check("Duty %s" % s["id"], xi.cell(row=row, column=9).value, s["duty"])
check("Total hot", xi["I23"].value, TOT_HOT)
check("Total cold", xi["I24"].value, TOT_COLD)
check("Net", xi["I25"].value, TOT_COLD - TOT_HOT)
check("Current hot utility", xi["D28"].value, CUR_HOT)
check("Current cold utility", xi["D29"].value, CUR_COLD)
check("Check 1 net reboiler", xi["D32"].value, LPC_GROSS - by_id["C3"]["duty"])
check("Check 2 C1 vs 18,233", xi["D33"].value, by_id["C1"]["duty"])
check("Check 3 scrubber heat", xi["D34"].value, by_id["H1"]["CP"] * (107.5 - 35.0))
check("Check 4 mixing T", xi["D35"].value,
      (32660 * 120 + 12080 * 120 + 17891 * 47.9) / 62631, abs_tol=1.5)
check("Check 5 balance", xi["D36"].value, 0.0, abs_tol=100.0)
check_text("Check 1 verdict", xi["I32"].value, "INFO")  # reference only, not a gate
check_text("Check 2 verdict", xi["I33"].value, "PASS")
check_text("Check 3 verdict", xi["I34"].value, "FLAG")
check_text("Check 4 verdict", xi["I35"].value, "FLAG")
check_text("Check 5 verdict", xi["I36"].value, "PASS")

# Calculations: four problem-table blocks
blocks = {"base": (3, REF[10.0]), "dt5": (106, REF[5.0]),
          "dt15": (182, REF[15.0]), "dt20": (258, REF[20.0])}
for name, (R0, ref) in blocks.items():
    check("%s Qhmin" % name, xc.cell(row=R0 + 69, column=3).value, ref["Qhmin"])
    check("%s Qcmin" % name, xc.cell(row=R0 + 70, column=3).value, ref["Qcmin"])
    check("%s pinch shifted" % name, xc.cell(row=R0 + 71, column=3).value,
          ref["pinch_shifted"], abs_tol=1.5)
    check("%s pinch hot" % name, xc.cell(row=R0 + 72, column=3).value,
          ref["pinch_hot"], abs_tol=1.5)
    check("%s pinch cold" % name, xc.cell(row=R0 + 73, column=3).value,
          ref["pinch_cold"], abs_tol=1.5)
# base-case cascade R values (R0 + 23 intervals), mapped by boundary temperature
# (Excel's sorted list has 24 entries with duplicates; Python uses unique boundaries)
def idx_of(t):
    return next(i for i, d in enumerate(BASE["D"]) if abs(d - t) < 1e-9)


sorted_xl = [xc.cell(row=21 + k, column=2).value for k in range(24)]
for j in range(24):
    check("Cascade R at %.1f C" % sorted_xl[j],
          xc.cell(row=47 + j, column=10).value, BASE["R"][idx_of(sorted_xl[j])],
          abs_tol=50.0)
# base-case composite curves
for j in range(24):
    t = xc.cell(row=80 + j, column=1).value
    k = idx_of(t)
    check("Composite T %d" % j, t, BASE["D"][k], abs_tol=1.5)
    check("Composite H hot %d" % j, xc.cell(row=80 + j, column=2).value, BASE["Hh"][k], abs_tol=50.0)
    check("Composite H cold %d" % j, xc.cell(row=80 + j, column=3).value, BASE["Hc"][k], abs_tol=50.0)
    check("Composite H cold shifted %d" % j, xc.cell(row=80 + j, column=4).value,
          BASE["Hc"][k] + BASE["Qhmin"], abs_tol=50.0)

# Results: key results, sensitivity, matches, checks
check("Results pinch hot", xr["B5"].value, BASE["pinch_hot"], abs_tol=1.5)
check("Results pinch cold", xr["B6"].value, BASE["pinch_cold"], abs_tol=1.5)
check("Results Qhmin", xr["B7"].value, BASE["Qhmin"])
check("Results Qcmin", xr["B8"].value, BASE["Qcmin"])
check("Results current hot", xr["B9"].value, CUR_HOT)
check("Results current cold", xr["B10"].value, CUR_COLD)
check("Results hot saving kW", xr["B11"].value, CUR_HOT - BASE["Qhmin"])
check("Results hot saving %", xr["C11"].value, 1 - BASE["Qhmin"] / CUR_HOT, rel=0.01)
check("Results cold saving kW", xr["B12"].value, CUR_COLD - BASE["Qcmin"])
check("Results cold saving %", xr["C12"].value, 1 - BASE["Qcmin"] / CUR_COLD, rel=0.01)
check("Results heat recovered", xr["B13"].value, TOT_COLD - BASE["Qhmin"])
check("Results N min units", xr["B14"].value, N_MIN, rel=0.0, abs_tol=0.5)
for i, dt in enumerate((5, 10, 15, 20)):
    row = 18 + i
    ref = REF[float(dt)]
    check("Sens %d Qhmin" % dt, xr.cell(row=row, column=2).value, ref["Qhmin"])
    check("Sens %d Qcmin" % dt, xr.cell(row=row, column=3).value, ref["Qcmin"])
    check("Sens %d pinch hot" % dt, xr.cell(row=row, column=4).value,
          ref["pinch_hot"], abs_tol=1.5)
    check("Sens %d pinch cold" % dt, xr.cell(row=row, column=5).value,
          ref["pinch_cold"], abs_tol=1.5)
    check("Sens %d hot saving" % dt, xr.cell(row=row, column=6).value,
          1 - ref["Qhmin"] / CUR_HOT, rel=0.01)
for i, m in enumerate(MATCHES):
    check("Match %d" % (i + 1), xr.cell(row=25 + i, column=2).value, m)
check("Residual hot utility", xr["B30"].value, BASE["Qhmin"])
check("Residual cold utility", xr["B31"].value, BASE["Qcmin"])
check("Results check 1", xr["B34"].value, 0.0, abs_tol=100.0)
check("Results check 2", xr["B35"].value, 0.0, abs_tol=100.0)
check("Results check 3", xr["B36"].value, 0.0, abs_tol=100.0)
check_text("Results check 1 verdict", xr["D34"].value, "PASS")
check_text("Results check 2 verdict", xr["D35"].value, "PASS")
check_text("Results check 3 verdict", xr["D36"].value, "PASS")

# Worked example: stream summary duties
for i, s in enumerate(streams):
    check("Worked example duty %s" % s["id"], xw.cell(row=14 + i, column=6).value, s["duty"])

print("Qhmin %.1f kW  Qcmin %.1f kW  pinch %.1f/%.1f C  Nmin %d units" % (
    BASE["Qhmin"], BASE["Qcmin"], BASE["pinch_hot"], BASE["pinch_cold"], N_MIN))
print("Current hot %.1f kW, cold %.1f kW; hot saving %.1f%%, cold saving %.1f%%" % (
    CUR_HOT, CUR_COLD, 100 * (1 - BASE["Qhmin"] / CUR_HOT),
    100 * (1 - BASE["Qcmin"] / CUR_COLD)))
print("Matches: %s  sum %.1f kW" % (
    ["%.1f" % m for m in MATCHES], sum(MATCHES)))
print("%d passed, %d failed" % (passed, failed))
for f in fails:
    print("  FAIL:", f)
sys.exit(1 if failed else 0)
