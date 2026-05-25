"""Example: Dimer interaction energy calculation workflow."""

from psa.gaussian.input_gen import make_interaction
from psa.gaussian.output_parser import parse_log

# Step 1: Generate interaction energy input files
print("=== Generating interaction energy inputs ===")
files = make_interaction(
    complex_xyz="dimer.xyz",
    fragment_a_xyz="monomer_a.xyz",
    fragment_b_xyz="monomer_b.xyz",
    charge_complex=0,
    charge_a=0,
    charge_b=0,
    method="wb97xd",
    basis="def2svp",
    out_prefix="dimer_ies",
)
print(f"Generated {len(files)} input files")

# Step 2: After running Gaussian, parse the results
print("\n=== Parsing results ===")
for f in ["dimer_ies_complex.log", "dimer_ies_fragA.log", "dimer_ies_fragB.log"]:
    try:
        data = parse_log(f, verbose=False)
        if data.scf_energies:
            print(f"  {f}: E = {data.scf_energies[-1]:.6f} Hartree")
    except FileNotFoundError:
        print(f"  {f}: not found (run Gaussian first)")

# Step 3: Calculate interaction energy
print("\n=== Interaction Energy ===")
print("E_int = E_complex - E_fragA - E_fragB")
print("(Run Gaussian on the generated files first)")
