"""Example: Complete GROMACS MD workflow for polymer systems."""

from psa.gromacs.analysis_template import generate_analysis_template
from psa.gromacs.workflow import make_workflow

# Step 1: Generate all MDP files and workflow script
print("=== Generating GROMACS workflow ===")
files = make_workflow("./md_setup")
print(f"Generated {len(files)} files in ./md_setup/")

# Step 2: Generate analysis script for polymer-ion system
print("\n=== Generating analysis script ===")
generate_analysis_template("polymer-ion", "./md_setup/analysis.sh")

# Step 3: Run the workflow (uncomment when ready)
# import subprocess
# subprocess.run(["bash", "./md_setup/run_workflow.sh"])

# Step 4: After MD, run analysis
# subprocess.run(["bash", "./md_setup/analysis.sh", "md.xtc", "conf.gro"])
