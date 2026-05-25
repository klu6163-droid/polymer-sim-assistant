"""Example: LAMMPS tensile test simulation workflow."""

from psa.lammps.input_gen import make_minimization, make_tensile
from psa.lammps.output_parser import parse_log

# Step 1: Generate minimization input
print("=== Generating minimization input ===")
make_minimization("minimization.in")

# Step 2: Generate tensile test input
print("\n=== Generating tensile test input ===")
make_tensile("tensile_test.in")

# Step 3: After running LAMMPS, parse the log
print("\n=== Parsing LAMMPS log ===")

try:
    result = parse_log("log.lammps")
    if result["normal_termination"]:
        print("Simulation completed successfully!")
        if result["thermo_data"]:
            temps = [d["temp"] for d in result["thermo_data"]]
            print(f"  Average temperature: {sum(temps)/len(temps):.2f} K")
    else:
        print("Simulation did not complete normally")
        if result["issues"]:
            print(f"  Issues: {', '.join(result['issues'])}")
except FileNotFoundError:
    print("  log.lammps not found (run LAMMPS first)")
