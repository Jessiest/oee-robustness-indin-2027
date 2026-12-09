# Beyond OEE Measurement: Assessing Numerical and Diagnostic Robustness under Industrial Data Constraints

Computational research artifact accompanying a manuscript prepared for submission to IEEE INDIN 2027. The manuscript is under preparation; no acceptance or publication is implied.

## Overview

This project investigates the numerical and diagnostic sensitivity of Overall Equipment Effectiveness (OEE) to industrial data limitations and alternative modeling conventions. The workflow audits temporal coverage, reconstructs production events and cycle intervals, evaluates alternative OEE scenarios, and examines the robustness of conclusions across those scenarios.

The repository is a demonstration of the computational methodology, not a release of the original industrial dataset or a certified OEE implementation.

## Repository structure

```text
.
├── 01_Raw_Data/
│   ├── README.md
│   └── M01/ ... M04/        # Synthetic CSV files, generated locally
├── 03_notebooks/
│   ├── 01_Temporal_Data_Audit.ipynb
│   ├── 02_Operating_Regime_Analysis.ipynb
│   ├── 03_OEE_Scenario_Model.ipynb
│   ├── 04_Robustness_Validation.ipynb
│   └── 05_Review_Validation.ipynb
├── 04_Results/              # Generated locally by the notebooks
├── generate_synthetic_data.py
├── requirements.txt
├── .gitignore
└── README.md
```

The `01_Raw_Data` directory may initially contain only its README, and `04_Results` is created during execution. Neither the generated CSV files nor the computed results need to be committed to the repository.

## Data availability

The original industrial machine-state, part-counter and alarm records are not included. A fictional demonstration dataset can be generated with `generate_synthetic_data.py`. The generator does not read or derive values from the original industrial records. It uses a fixed random seed (`817203`) and produces 66 semicolon-delimited CSV files for four simulated machines across 22 available machine-months, from March through August 2026.

The dataset includes intentionally missing months, duplicate and conflicting state observations, microstops and longer stops, zero-only counter sequences, simultaneous piece flags, events outside machining, events at state boundaries, Sunday records and malformed alarm rows. These cases are intended to exercise the computational workflow, not to approximate the real frequencies or distributions.

**The synthetic demonstration does not reproduce the numerical results reported in the industrial case study.** Exact numerical reproduction requires access to the authorized original industrial records (or an equivalent authorized dataset). Do not combine the synthetic data with any industrial files.

## Installation

The reference environment uses Python 3.13.5. Direct scientific dependencies and the Jupyter environment are pinned in `requirements.txt`; transitive dependencies are not fully locked.

Open a terminal in the project root and create an isolated environment.

### Windows (PowerShell)

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Linux or macOS

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Execution

1. Ensure that the project directory contains `03_notebooks` and `generate_synthetic_data.py`.
2. Generate the synthetic data from the project root. If the supplied synthetic CSVs are already present, skip this command. The generator intentionally refuses to overwrite an existing CSV dataset.

   Windows:
   ```powershell
   .\.venv\Scripts\python.exe generate_synthetic_data.py
   ```

   Linux or macOS:
   ```bash
   .venv/bin/python generate_synthetic_data.py
   ```

3. Launch JupyterLab from the project root.

   Windows:
   ```powershell
   .\.venv\Scripts\python.exe -m jupyterlab
   ```

   Linux or macOS:
   ```bash
   .venv/bin/python -m jupyterlab
   ```

4. Open the notebooks in `03_notebooks` and execute all cells in numerical order, using the Python kernel associated with the environment above. Keep the project directory structure unchanged. The notebooks detect the project root from the working directory; if necessary, set `PROJECT_ROOT` explicitly in the configuration cell.
5. Confirm that each notebook finishes without errors before proceeding to the next. Outputs are written to `04_Results` (or an existing directory with the equivalent name, regardless of capitalization). Start with a clean output directory for a new independent demonstration run.

## Computational workflow

| Notebook | Purpose |
| --- | --- |
| `01_Temporal_Data_Audit.ipynb` | Audit monthly files, reconstruct within-file machine-state intervals, flag uncertain coverage and align production events with the reconstructed intervals. |
| `02_Operating_Regime_Analysis.ipynb` | Reconstruct cycle observations, distinguish first-completion and between-completion intervals, and examine temporal operating regimes. |
| `03_OEE_Scenario_Model.ipynb` | Evaluate alternative stop classifications and frozen cycle references on available and common observation supports. |
| `04_Robustness_Validation.ipynb` | Check numerical reproduction of the scenario model, time-window stability, boundary sensitivity and physical consistency. |
| `05_Review_Validation.ipynb` | Perform supplementary state-sequence, alarm-alignment, zero-counter, reference-sensitivity and exploratory block-resampling analyses. |

## Experimental design and assumptions

The reference calibration period is March–May 2026, and the scenario evaluation period is June–August 2026. The model evaluates a factorial design with three stop thresholds (60, 120 and 300 seconds), three STANDBY conventions (availability loss, threshold-based classification and exclusion), and three cycle-time reference criteria (the provisional 154-second target and historical P5 and P50 references). Cross-machine comparisons use the exact common inferred observation support, while machine-specific estimates can use each machine's own available support.

The nominal planned calendar is Monday–Saturday, 24 hours per day. This is a modeling convention rather than a verified operating schedule. State continuity is inferred only within monthly observation files; missing periods and conflicting observations are not automatically imputed. FAULTED is treated as an availability loss. WARMUP and BLOCKEDBYQC are provisionally treated as availability losses. Positive counter events are used for production counts; zero-only rows are not verified production completions. Quality is evaluated using mean event-level yield. Performance above 100% is not silently capped and is treated as a consistency warning. The supplementary block-resampling analysis uses a fixed seed (`20261206`) and is exploratory, not a population confidence interval.

The 154-second target is not asserted to be a validated engineering ideal. Statistical operating regimes do not establish product identities, technical capacity or causal responsibility for losses. All industrial conclusions remain conditional on the observation and classification assumptions.

## Outputs and interpretation

The notebooks write intermediate audit tables, cycle observations, scenario-level metrics, validation tables and figures to their respective subdirectories of `04_Results`. These outputs are derived from whichever input data are supplied. With the provided generator, all numerical outputs are synthetic demonstration results. They must not be presented as observations of the original industrial case.

## Citation and permissions

The final author list, publication reference, software version and persistent identifier will be added after confirmation. No DOI or publication identifier has been assigned in this draft. Code and data distribution and the final software license are subject to authorization by the relevant rights holders. Do not redistribute restricted material.
