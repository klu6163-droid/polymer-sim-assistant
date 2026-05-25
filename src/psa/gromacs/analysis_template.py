"""GROMACS analysis template generator."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console

console = Console()

# Analysis scripts for different system types
ANALYSIS_TEMPLATES: dict[str, str] = {
    "polymer": """#!/bin/bash
# GROMACS analysis script for polymer systems
# Usage: bash analysis.sh <trajectory> <structure>

TRJ=${1:-md.xtc}
STR=${2:-conf.gro}

echo "=== Radius of Gyration (Rg) ==="
echo "System" | gmx gyrate -f $TRJ -s $STR -o gyrate.xvg

echo "=== RDF (all atom) ==="
echo "System System" | gmx rdf -f $TRJ -s $STR -o rdf_all.xvg

echo "=== MSD ==="
echo "System" | gmx msd -f $TRJ -s $STR -o msd.xvg

echo "=== Energy ==="
gmx energy -f md.edr -o energy.xvg <<< "10 0"

echo "=== Temperature ==="
gmx energy -f md.edr -o temperature.xvg <<< "15 0"

echo "=== Pressure ==="
gmx energy -f md.edr -o pressure.xvg <<< "16 0"

echo "=== Density ==="
gmx energy -f md.edr -o density.xvg <<< "22 0"
""",
    "polymer-ion": """#!/bin/bash
# GROMACS analysis script for polymer-ion systems
# Includes H-bond and ion distribution analysis
# Usage: bash analysis.sh <trajectory> <structure>

TRJ=${1:-md.xtc}
STR=${2:-conf.gro}

echo "=== Radius of Gyration (Rg) ==="
echo "System" | gmx gyrate -f $TRJ -s $STR -o gyrate.xvg

echo "=== RDF (polymer-ion) ==="
echo "Ion Polymer" | gmx rdf -f $TRJ -s $STR -o rdf_ion_polymer.xvg -ref 1 -sel 2

echo "=== RDF (ion-ion) ==="
echo "Ion Ion" | gmx rdf -f $TRJ -s $STR -o rdf_ion_ion.xvg -ref 1 -sel 1

echo "=== H-bond analysis ==="
echo "System System" | gmx hbond -f $TRJ -s $STR -num hbond.xvg

echo "=== MSD (ions) ==="
echo "Ion" | gmx msd -f $TRJ -s $STR -o msd_ion.xvg

echo "=== Energy ==="
gmx energy -f md.edr -o energy.xvg <<< "10 0"

echo "=== Density ==="
gmx energy -f md.edr -o density.xvg <<< "22 0"
""",
    "hydrogel": """#!/bin/bash
# GROMACS analysis script for hydrogel systems
# Includes water penetration and network analysis
# Usage: bash analysis.sh <trajectory> <structure>

TRJ=${1:-md.xtc}
STR=${2:-conf.gro}

echo "=== Radius of Gyration (Rg) ==="
echo "Polymer" | gmx gyrate -f $TRJ -s $STR -o gyrate.xvg

echo "=== RDF (water-polymer) ==="
echo "Water Polymer" | gmx rdf -f $TRJ -s $STR -o rdf_water_polymer.xvg

echo "=== Water count in solvent box ==="
echo "System" | gmx select -f $TRJ -s $STR -os water_count.xvg -select "water"

echo "=== MSD (water) ==="
echo "Water" | gmx msd -f $TRJ -s $STR -o msd_water.xvg

echo "=== Energy ==="
gmx energy -f md.edr -o energy.xvg <<< "10 0"

echo "=== Density ==="
gmx energy -f md.edr -o density.xvg <<< "22 0"
""",
    "tpu": """#!/bin/bash
# GROMACS analysis script for TPU (thermoplastic polyurethane) systems
# Includes soft/hard segment analysis
# Usage: bash analysis.sh <trajectory> <structure>

TRJ=${1:-md.xtc}
STR=${2:-conf.gro}

echo "=== Radius of Gyration (Rg) ==="
echo "System" | gmx gyrate -f $TRJ -s $STR -o gyrate.xvg

echo "=== RDF (hard-soft segment) ==="
echo "Hard Soft" | gmx rdf -f $TRJ -s $STR -o rdf_hard_soft.xvg

echo "=== H-bond analysis ==="
echo "System System" | gmx hbond -f $TRJ -s $STR -num hbond.xvg

echo "=== MSD ==="
echo "System" | gmx msd -f $TRJ -s $STR -o msd.xvg

echo "=== Energy ==="
gmx energy -f md.edr -o energy.xvg <<< "10 0"

echo "=== Temperature ==="
gmx energy -f md.edr -o temperature.xvg <<< "15 0"

echo "=== Pressure ==="
gmx energy -f md.edr -o pressure.xvg <<< "16 0"
""",
}


def generate_analysis_template(system: str = "polymer", out: str = "analysis.sh") -> str:
    """Generate an analysis shell script for the given system type."""
    script = ANALYSIS_TEMPLATES.get(system)
    if not script:
        console.print(f"[red]Error:[/red] Unknown system type '{system}'")
        console.print(f"Available: {list(ANALYSIS_TEMPLATES.keys())}")
        return ""

    out_path = Path(out) if out else Path("analysis.sh")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(script, encoding="utf-8")
    console.print(f"[green]Generated:[/green] {out_path}")
    console.print(f"[dim]Run with: bash {out_path} <trajectory.xtc> <structure.gro>[/dim]")
    return str(out_path)
