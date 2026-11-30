import glob
import os
import re

 

results_dir = "results"
records = []

# Find all coefficient.dat files under results/<model>/<yPlus>/postProcessing/
coeff_files = sorted(glob.glob(os.path.join(results_dir, "*", "*", "postProcessing", "*", "*", "coefficient.dat")))

for c_file in coeff_files:
    parts = c_file.split(os.sep)
    model = parts[1]            # e.g., kEpsion or kOmegaSST
    yPlus_str = parts[2]        # e.g., 0.05, 1, 2, 5, 10, 30, 50, 100
    yPlus_val = float(yPlus_str)

    # Read last non-empty line of coefficient.dat
    with open(c_file, "r") as f:
        lines = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    if not lines:
        continue

    c_cols = lines[-1].split()
    iter_val = int(float(c_cols[0]))
    cd_total = float(c_cols[1])

    # Find matching force.dat in the same case folder
    case_dir = os.path.join(results_dir, model, yPlus_str)
    force_matches = glob.glob(os.path.join(case_dir, "postProcessing", "*", "*", "force.dat"))

    fx_total, fx_pressure, fx_viscous = None, None, None
    if force_matches:
        with open(force_matches[0], "r") as f:
            f_lines = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        if f_lines:
            # Extract all parenthesized vectors: (total_x total_y total_z) (p_x p_y p_z) (v_x v_y v_z)
            vectors = re.findall(r"\(([^()]+)\)", f_lines[-1])
            if len(vectors) >=1:
                fx_total = float(vectors[0].split()[0])
            if len(vectors) >=2:
                fx_total = float(vectors[1].split()[0])
            if len(vectors) >=3:
                fx_total = float(vectors[2].split()[0])

    records.append({
        "Model": model,
        "yPlus": yPlus_val,
        "Iter": iter_val,
        "Drag_Force_Fx": fx_total,
        "Viscous_Fx": fx_viscous,
        "Pressure_Fx": fx_pressure,
        "Cd": cd_total
    })

if not records:
    print("No coefficient.dat files found! Check that postProcessing floders exist inside results/<model>/<yPlus>/.")
    exit(1)

# Sort by Model then yPlus ascending
records.sort(key=lambda r: (r["Model"], r["yPlus"]))

# 1. Print formatted table to terminal
print("\n== DRAG FORCE & DRAG COEFFICENT COMPARISON (bottomWall) ===")
header = f"{'Model':<12} {'yPlus':>38} {'Iter':>7} {'Drag_Force_Fx':>15} {'Viscous_Fx':>15} {'Cd':>15}"
print(header)
print("-" * len(header))
for r in records:
    print("{:<12} {:>8.2f} {:7d} {:>15.6e} {:>15.6e} {:>15.6e}".format(r["Model"], r["yPlus"], r["Iter"], r["Drag_Force_Fx"], r["Viscous_Fx"], r["Pressure_Fx"], r["Cd"]))

# 2. Print side-by-side comparison (kEpsilon vs kOmegaSST) by yPlus
yPlus_list = sorted(list(set(r["yPlus"] for r in records)))
lookup = {(r["Model"], r["yPlus"]): r for r in records}

print("\n=== SIDE-BY-SIDE COMPARISON BY yPlus ===")
s_header = f"{'yPlus':>8} | {'kEpsilon Fx':>14} {'kOmegaSST Fx':>14} | {'kEpsion Cd':>14} {'kOmegaSST Cd':>14}"
print(s_header)
print("-" * len(s_header))
for yp in yPlus_list:
    ke = lookup.get(("kEpsilon", yp))
    ko = lookup.get(("kOmegaSST", yp))
    ke_fx = f"{ke['Drag_Force_Fx']:.6e}" if ke else "N/A"
    ko_fx = f"{ko['Drag_Force_Fx']:.6e}" if ko else "N/A"
    ke_cd = f"{ke['Cd']:.6e}" if ke else "N/A"
    ko_cd = f"{ko['Cd']:.6e}" if ko else "N/A"
    print(f"{yp:>8.2f} | {ke_fx:>14} {ko_fx:>14} | {ke_cd:>14} {ko_cd:>14}")

# 3. Save to CSV
csv_file = "drag_compariosn_summary.csv"
with open(csv_file, "w", newline="") as f:
    write = csv.DictWriter(f, filednames=["Model", "yPlus", "Iter", "Drag_Force_Fx", "Viscous_Fx", "Pressure_Fx", "Cd"])
    writer.writeheader()
    writer.writerows(records)

print(f"\nSaved full summary to: {csv_file}")