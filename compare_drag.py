#!/usr/bin/env python3
"""Compare drag force and drag coefficient on bottomWall for every
turbulence model / yPlus case found under results/<model>/<yPlus>/.

Reads the last row of
    postProcessing/forces_bottomWall/*/force.dat       -> total/pressure/viscous Fx
    postProcessing/forceCoeffs_bottomWall/*/coefficient.dat -> Cd
and writes
    drag_comparison_summary.csv
    drag_comparison.png   (drag force Fx and Cd vs yPlus, one line per model)

Usage:  python3 compare_drag.py [results_dir]
"""
import csv
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

results_dir = sys.argv[1] if len(sys.argv) > 1 else "results"
CD_SANE_MAX = 1.0  # |Cd| above this means the run diverged


def last_data_row(path):
    with open(path) as f:
        rows = [l.split() for l in f if l.strip() and not l.startswith("#")]
    return rows[-1] if rows else None


def parse_force_row(row):
    """force.dat columns: time, total(xyz), pressure(xyz), viscous(xyz).
    Handles both plain and parenthesised vector formats."""
    vals = [float(v.strip("()")) for v in row if v.strip("()")]
    # vals[0] = time, then 9 numbers
    return vals[0], vals[1], vals[4], vals[7]  # time, total_x, pressure_x, viscous_x


records = []
for c_file in sorted(glob.glob(os.path.join(
        results_dir, "*", "*", "postProcessing", "forceCoeffs_bottomWall", "*", "coefficient.dat"))):
    parts = c_file.split(os.sep)
    model, yp_str = parts[-6], parts[-5]
    case = os.path.join(results_dir, model, yp_str)

    crow = last_data_row(c_file)
    f_files = sorted(glob.glob(os.path.join(
        case, "postProcessing", "forces_bottomWall", "*", "force.dat")))
    frow = last_data_row(f_files[0]) if f_files else None
    if crow is None or frow is None:
        print(f"skipping {case}: empty or missing data")
        continue

    it, fx, fx_p, fx_v = parse_force_row(frow)
    cd = float(crow[1])
    records.append({
        "Model": model, "yPlus": float(yp_str), "Iter": int(float(crow[0])),
        "Drag_Force_Fx": fx, "Pressure_Fx": fx_p, "Viscous_Fx": fx_v, "Cd": cd,
        "Diverged": abs(cd) > CD_SANE_MAX,
    })

if not records:
    sys.exit(f"No data found under {results_dir}/<model>/<yPlus>/postProcessing/")

records.sort(key=lambda r: (r["Model"], r["yPlus"]))
models = sorted({r["Model"] for r in records})
lookup = {(r["Model"], r["yPlus"]): r for r in records}

# ---- tables -------------------------------------------------------------
hdr = f"{'Model':<10} {'yPlus':>7} {'Iter':>6} {'Fx_total':>13} {'Fx_pressure':>13} {'Fx_viscous':>13} {'Cd':>12}  note"
print("\n=== DRAG FORCE & DRAG COEFFICIENT (bottomWall, last iteration) ===")
print(hdr)
print("-" * len(hdr))
for r in records:
    note = "DIVERGED" if r["Diverged"] else ""
    print(f"{r['Model']:<10} {r['yPlus']:>7g} {r['Iter']:>6d} {r['Drag_Force_Fx']:>13.5e} "
          f"{r['Pressure_Fx']:>13.5e} {r['Viscous_Fx']:>13.5e} {r['Cd']:>12.5e}  {note}")

print("\n=== SIDE BY SIDE BY yPlus ===")
print(f"{'yPlus':>7} | " + " ".join(f"{m+' Fx':>16}" for m in models) + " | "
      + " ".join(f"{m+' Cd':>16}" for m in models))
for yp in sorted({r["yPlus"] for r in records}):
    fx = [lookup.get((m, yp)) for m in models]
    s_fx = " ".join(f"{(r['Drag_Force_Fx'] if r else float('nan')):>16.5e}" for r in fx)
    s_cd = " ".join(f"{(r['Cd'] if r else float('nan')):>16.5e}" for r in fx)
    print(f"{yp:>7g} | {s_fx} | {s_cd}")

# ---- csv ----------------------------------------------------------------
csv_file = "drag_comparison_summary.csv"
with open(csv_file, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(records[0].keys()))
    w.writeheader()
    w.writerows(records)

# ---- plot ---------------------------------------------------------------
style = {"kEpsilon": ("tab:blue", "o"), "kOmegaSST": ("tab:red", "s")}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
for ax, key, ylabel, title in (
        (axes[0], "Drag_Force_Fx", "Drag force $F_x$ (N, per unit setup span)", "Drag force on bottomWall"),
        (axes[1], "Cd", "Drag coefficient $C_d$", "Drag coefficient on bottomWall")):
    for m in models:
        good = [r for r in records if r["Model"] == m and not r["Diverged"]]
        bad = [r for r in records if r["Model"] == m and r["Diverged"]]
        color, marker = style.get(m, (None, "^"))
        ax.plot([r["yPlus"] for r in good], [r[key] for r in good],
                marker=marker, color=color, label=m)
        for r in good:
            ax.annotate(f"{r[key]:.3g}", (r["yPlus"], r[key]), textcoords="offset points",
                        xytext=(0, 7), ha="center", fontsize=7, color=color)
        if bad:
            ax.plot([], [], "x", color=color, label=f"{m} (diverged, omitted: y+="
                    + ",".join(f"{r['yPlus']:g}" for r in bad) + ")")
    ax.set_xscale("log")
    ax.set_xlabel("target $y^+$ (mesh)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig("drag_comparison.png", dpi=200)

print(f"\nSaved: {csv_file}, drag_comparison.png")
