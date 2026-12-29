# Auditing OEE Reports under Incomplete Industrial Data: A Case Study and Controlled Fault Tests

Computational research artifact accompanying a manuscript prepared for submission to IEEE INDIN 2027. The manuscript is under preparation; no acceptance or publication is implied.

## Overview

This project examines which Overall Equipment Effectiveness (OEE) results and comparisons can be supported when industrial logs are incomplete or ambiguous. The workflow audits temporal coverage, reconstructs production events and cycle intervals, evaluates alternative OEE definitions, and checks the stability of comparisons. The reporting audit connects five checks to practical reporting decisions: time support, count consistency, cycle unit and reference, stop definitions, and comparison stability.

The V5 supplement extends the original notebooks with controlled fault-injection studies, detection and false-alarm sensitivity under variable cadence and product mix, reference sensitivity, and availability, performance and quality (A, P, Q) calculations. Its thresholds are provisional investigation rules, not validated industrial acceptance criteria.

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
├── 04_Results/              # Generated locally; not committed
├── reporting-audit-v5/
│   ├── 07_Reporting_Audit.py
│   ├── 08_Temporal_Reporting_Extension.py
│   ├── 09_Protocol_Fault_Injection.py
│   ├── 10_Weekly_Diagnostic_Figure.py
│   ├── 11_Gradient_Fault_Study.py
│   ├── 12_Industrial_Reference_Sensitivity.py
│   ├── 13_Reporting_Figures.py
│   ├── reporting_rules.py
│   ├── synthetic_results/   # Explicitly fictional simulation outputs
│   └── README.md
├── generate_synthetic_data.py
├── requirements.txt
├── .gitignore
└── README.md
```

`01_Raw_Data` may initially contain only its README. `04_Results` is created during execution. Neither the generated input CSVs nor locally computed results should be committed. The V5 supplement includes a narrowly scoped exception for its explicitly synthetic reference results.

## Data availability

The original industrial machine-state, part-counter and alarm records are not included. Detailed derived industrial outputs are not distributed. The manuscript reports selected anonymized summaries; public release of these summaries requires data-owner authorization before submission.

A fictional demonstration dataset can be generated with `generate_synthetic_data.py`. The generator does not read or derive values from the original industrial records. It uses a fixed random seed (`817203`) and produces 66 semicolon-delimited CSV files for four simulated machines across 22 available machine-months, from March through August 2026. It includes intentionally absent months, duplicate and conflicting state observations, microstops and longer stops, zero-only counter sequences, simultaneous piece flags, events outside machining, events at state boundaries, Sunday records and malformed alarm rows. These cases exercise the workflow, not approximate actual frequencies or distributions.

**Synthetic demonstrations do not reproduce the numerical results of the industrial case.** Exact industrial reproduction requires authorized access to the original records and processed inputs. Do not mix synthetic data with industrial files.

## Installation

The original reference environment uses Python 3.13.5. Direct scientific dependencies and Jupyter are pinned in `requirements.txt`; transitive dependencies are not fully locked. The supplementary scripts use Python 3.10+ and NumPy, pandas and Matplotlib.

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

## Execution: original demonstration

1. Ensure that the project directory contains `03_notebooks` and `generate_synthetic_data.py`.
2. Generate synthetic data from the project root. If synthetic CSVs are already present, skip this command. The generator intentionally refuses to overwrite an existing CSV dataset.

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
5. Confirm that each notebook finishes without errors before proceeding to the next. Outputs are written to `04_Results` (or an existing directory with the equivalent name). Use a separate output directory for a new independent demonstration run.

## Computational workflow

| Notebook | Purpose |
| --- | --- |
| `01_Temporal_Data_Audit.ipynb` | Audit monthly files, reconstruct within-file machine-state intervals, flag uncertain coverage and align production events with the reconstructed intervals. |
| `02_Operating_Regime_Analysis.ipynb` | Reconstruct cycle observations, distinguish first-completion and between-completion intervals, and examine temporal operating regimes. |
| `03_OEE_Scenario_Model.ipynb` | Evaluate alternative stop classifications and frozen cycle references on available and common observation supports. |
| `04_Robustness_Validation.ipynb` | Check numerical reproduction of the scenario model, time-window stability, boundary sensitivity and physical consistency. |
| `05_Review_Validation.ipynb` | Perform supplementary state-sequence, alarm-alignment, zero-counter, reference-sensitivity and exploratory block-resampling analyses. |

## V5 reporting audit and controlled tests

The latest supplement is documented in [reporting-audit-v5/README.md](reporting-audit-v5/README.md). It retains the original notebooks and adds the following scripts:

| Script | Purpose |
| --- | --- |
| `07_Reporting_Audit.py` | Reconstruct reporting comparisons on matched common time. |
| `08_Temporal_Reporting_Extension.py` | Examine long intervals, alternative calendars, weekly throughput and stability. |
| `09_Protocol_Fault_Injection.py` | Verify reporting checks using known synthetic alterations. |
| `10_Weekly_Diagnostic_Figure.py` | Generate the supplementary weekly diagnostic figure. |
| `11_Gradient_Fault_Study.py` | Study count-loss detection and false alarms across loss levels, thresholds, cadence variability, product mix and genuine slowing. |
| `12_Industrial_Reference_Sensitivity.py` | Evaluate A, P, Q, reference selection, first completions and count consistency. |
| `13_Reporting_Figures.py` | Generate the reporting workflow and weekly diagnostic figures. |
| `reporting_rules.py` | Define provisional reporting checks used by the experiments. |

The two controlled synthetic experiments are independent of the industrial inputs and can be run without generating the original demonstration dataset or executing the notebooks.

Windows (from the project root):

```powershell
.\.venv\Scripts\python.exe reporting-audit-v5/09_Protocol_Fault_Injection.py --out 04_Results/09_Fault_Injection
.\.venv\Scripts\python.exe reporting-audit-v5/11_Gradient_Fault_Study.py --out 04_Results/11_Gradient_Fault_Study
```

Linux or macOS:

```bash
.venv/bin/python reporting-audit-v5/09_Protocol_Fault_Injection.py --out 04_Results/09_Fault_Injection
.venv/bin/python reporting-audit-v5/11_Gradient_Fault_Study.py --out 04_Results/11_Gradient_Fault_Study
```

The supplied [synthetic reference results](reporting-audit-v5/synthetic_results/) contain only fictional simulation outputs. The original demonstration and authorized industrial workflow are separate; detailed commands for the latter are in the supplement README.

## Experimental design and assumptions

The industrial reference calibration period is March–May 2026, and the evaluation period is June–August 2026. The model tests alternative stop thresholds (60, 120 and 300 seconds), STANDBY conventions and cycle references (the provisional 154-second line target and historical P5 and P50 references). Cross-machine comparisons use the exact common inferred observation support, while machine-specific estimates can use each machine's own available support.

The nominal calendar is Monday–Saturday, 24 hours per day. This is a modeling convention rather than an independently verified operating schedule. State continuity is inferred only within monthly observation files; missing periods and conflicting observations are not automatically imputed. FAULTED is treated as an availability loss. The supplier identifies BLOCKEDBYQC as periodic planned quality inspection: the gross reporting scope retains QC time and the net-QC scope excludes it. STANDBY remains unresolved. Zero-only rows are not verified completions. Quality is reported both by event and by piece. Performance above 100% is not silently capped; the 154-second line target is not a validated engineering ideal. Statistical regimes do not establish product identities or causal responsibility for losses.

The V5 controlled study uses fictional product types and independently simulated historical and evaluation windows. Count loss varies from 0% to 40%; five operating regimes and multiple upper count-ratio limits are tested. The study distinguishes flags under real counter loss from flags induced by genuine operating changes. Its Monte Carlo rates are conditional on the simulation assumptions, not estimates of detection accuracy in industry.

## Outputs and interpretation

The notebooks and supplementary scripts write intermediate audits, cycle observations, scenario metrics, validation tables and figures to `04_Results`. These outputs depend on the input data. With fictional inputs, outputs are fictional and must not be presented as observations of the industrial case. Do not distribute industrial outputs without authorization.

## Citation and permissions

Manuscript: *Auditing OEE Reports under Incomplete Industrial Data: A Case Study and Controlled Fault Tests*, prepared for IEEE INDIN 2027. Use the actual repository revision for computational reproducibility. No DOI or publication identifier has been assigned in this draft. Code and data distribution and the final software license are subject to authorization by the relevant rights holders. Do not redistribute restricted material.
