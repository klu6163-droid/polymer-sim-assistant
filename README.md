# polymer-sim-assistant

Computational chemistry and molecular dynamics workflow assistant for polymer materials.

## Features

### Gaussian

- **Input generation**: opt-freq, single-point, interaction energy, IRC standalone
- **Input checking**: validate `.gjf` and `.com` files before submission
- **Output parsing**: extract SCF energy, geometry, frequencies, and Gibbs free energy
- **Folder analysis**: scan result folders and summarize key properties
- **Batch analysis**: analyze multiple jobs and export to CSV
- **Restart generation**: create restart or standalone restart inputs from log files

### LAMMPS

- **Input generation**: minimization, NPT equilibration, tensile test, Tg scan
- **Log parsing**: detect normal termination, lost atoms, and bond errors

### GROMACS

- **MDP generation**: EM, NVT, NPT, and MD parameter files
- **Workflow generation**: complete EM -> NVT -> NPT -> MD pipeline
- **Analysis templates**: polymer, polymer-ion, hydrogel, and TPU systems

### HPC

- **Submit script generation**: SLURM and PBS templates for Gaussian, LAMMPS, and GROMACS
- **Output scanning**: detect job status, including completed, failed, timeout, and OOM
- **Job advisor**: suggest next steps based on error type

## Installation

```bash
cd polymer-sim-assistant
pip install -e ".[dev]"
```

## Quick Start - CLI

```bash
# Generate Gaussian opt+freq input
polymer-sim gaussian make opt-freq --xyz molecule.xyz --charge 0 --multiplicity 1 --out job.gjf

# Check input file
polymer-sim gaussian check job.gjf

# Parse output
polymer-sim gaussian parse job.log

# Analyze all logs in a folder
polymer-sim gaussian analyze-folder ./results

# Generate SLURM submission script
polymer-sim hpc make-submit --software gaussian --scheduler slurm --job-name myjob --input job.gjf --nproc 16 --mem 32GB --out submit.slurm

# Generate LAMMPS tensile test input
polymer-sim lammps make tensile --out tensile.in

# Generate GROMACS workflow
polymer-sim gromacs make-workflow --out-dir ./md_setup
```

## Quick Start - Local GUI

### Windows double-click launch

Double-click one of these files in the project root:

- `PolymerSimAssistant_UI.bat` - batch launcher
- `PolymerSimAssistant_UI.ps1` - PowerShell launcher

The launcher checks Python, installs missing dependencies when needed, starts Streamlit, and opens the browser.

### Command line launch

```bash
polymer-sim app
# or
polymer-sim-app
```

Then open <http://localhost:8501> in your browser.

### GUI capabilities

- **File drag and drop**: analyze Gaussian, LAMMPS, GROMACS, or HPC files in the browser
- **Folder analysis**: enter a local folder path to recursively scan computational chemistry files
- **Auto-detection**: identify file type and status from extension plus file contents
- **One-click actions**: parse outputs, check inputs, show parameter files, and generate restart inputs
- **Chinese interface**: the Streamlit UI is localized for Chinese-speaking users

> Important: the Streamlit app runs locally. It does not connect to a remote server, HPC cluster, or cloud service.
> No SSH connections are made and no jobs are submitted automatically.

## CLI Commands

| Command | Description |
| --- | --- |
| `polymer-sim gaussian make opt-freq` | Generate opt+freq input |
| `polymer-sim gaussian make sp` | Generate single-point input |
| `polymer-sim gaussian make interaction` | Generate interaction energy inputs |
| `polymer-sim gaussian make irc-standalone` | Generate standalone IRC input |
| `polymer-sim gaussian check` | Check input file |
| `polymer-sim gaussian parse` | Parse output file |
| `polymer-sim gaussian analyze-folder` | Analyze result folder |
| `polymer-sim gaussian batch-analyze` | Batch-analyze multiple folders |
| `polymer-sim gaussian make-restart` | Generate restart input |
| `polymer-sim gaussian make-standalone-from-log` | Generate standalone restart |
| `polymer-sim hpc make-submit` | Generate HPC submission script |
| `polymer-sim hpc scan-output` | Scan HPC output directory |
| `polymer-sim lammps make tensile` | Generate tensile test input |
| `polymer-sim lammps make tg` | Generate Tg scan input |
| `polymer-sim lammps parse` | Parse LAMMPS log file |
| `polymer-sim gromacs make-mdp` | Generate `.mdp` file |
| `polymer-sim gromacs make-workflow` | Generate full MD workflow |
| `polymer-sim gromacs analyze-template` | Generate analysis script |

## Project Structure

```text
polymer-sim-assistant/
|-- src/psa/                  # Main package
|   |-- app/                  # Streamlit GUI
|   |   |-- detector.py
|   |   `-- streamlit_app.py
|   |-- gaussian/             # Gaussian modules
|   |-- hpc/                  # HPC modules
|   |-- lammps/               # LAMMPS modules
|   |-- gromacs/              # GROMACS modules
|   |-- ui/                   # Streamlit UI helpers and renderers
|   |-- templates/            # Jinja2 templates
|   `-- cli.py                # CLI entry point
|-- tests/                    # Unit tests
|-- tools/                    # Release verification and cleanup scripts
`-- outputs/                  # Default output directory
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
python -m pytest tests/ -v

# Lint
python -m ruff check .

# Full Windows release verification
powershell -ExecutionPolicy Bypass -File tools\verify_release.ps1
```

## Release Verification on Windows

On Windows, `python -m build` may briefly create staging artifacts in the project root, including:

- `polymer-sim-assistant-<version>/`
- `build/`
- `src/*.egg-info`

The recommended release check is:

```powershell
powershell -ExecutionPolicy Bypass -File tools\verify_release.ps1
```

This script:

1. Cleans prior build artifacts
2. Runs pytest with `PYTHONDONTWRITEBYTECODE=1`
3. Runs ruff with its cache in a temp directory
4. Builds sdist and wheel to `%TEMP%\polymer-sim-build`
5. Verifies wheel contents
6. Cleans all staging/cache artifacts from the project root

Build artifacts are written to `%TEMP%\polymer-sim-build`.

## License

MIT
