# Reporting audit v5: gradient fault study and reference sensitivity

This supplements *Auditing OEE Reports under Incomplete Industrial Data: A Case Study and Controlled Fault Tests*. Copy this directory into the repository root, alongside `03_notebooks`. The v4 scripts are included unchanged for a self-contained extension; existing notebooks and prior repository files can remain in place.

## 1. Reproduce the synthetic tests

Python 3.10+ with `numpy`, `pandas` and `matplotlib` is required. From the repository root:

```bash
python reporting-audit-v5/09_Protocol_Fault_Injection.py --out 04_Results/09_Fault_Injection
python reporting-audit-v5/11_Gradient_Fault_Study.py --out 04_Results/11_Gradient_Fault_Study
```

The first script verifies the original audit rules with simple known alterations; it does not estimate industrial detection performance. The second uses a separately generated historical reference and evaluation window, two fictional product types (120 s and 180 s mean cycle times), 48 machining segments per window, random counter loss in 0–40% steps of 5 percentage points, two levels of lognormal cadence variation, a change in product mixture, genuine slowing, and combined changes. Each of five regimes has 500 independent seed-level trials. For each trial, dropout levels are nested on the same simulated truth. The flag is computed over realized counts, not nominal percentages. The upper limit varies from 1.10 to 1.50; the lower stays at 0.80. Reported Wilson intervals are pointwise across trials; the experiments do not estimate sensitivity or specificity in the industrial population. No model parameters are fitted from industrial records.

The output contains `gradient_trials.csv`, `gradient_rates.csv` and `gradient_detection.png`. The provided `synthetic_results/` contains the reference CSVs of both experiments, and the synthetic detection figure. Re-run comparisons may differ in the last floating-point digit across environments. **All included results are fictional.**

## 2. Repeat the case workflow on authorized processed inputs

Run the existing notebooks 01, 02 and 03 first. Use the actual directory names, or the corresponding ZIP archives, from the output of those notebooks. Below are example commands for the standardized `04_Results` structure:

```bash
python reporting-audit-v5/07_Reporting_Audit.py --audit 04_Results/01_Temporal_Audit --cycles 04_Results/02_Operating_Regime_Analysis --scenario 04_Results/03_OEE_Scenario_Model --out 04_Results/07_Reporting_Audit
python reporting-audit-v5/08_Temporal_Reporting_Extension.py --audit 04_Results/01_Temporal_Audit --scenario 04_Results/03_OEE_Scenario_Model --aggregates 04_Results/07_Reporting_Audit --out 04_Results/08_Temporal_Reporting
python reporting-audit-v5/12_Industrial_Reference_Sensitivity.py --audit 04_Results/01_Temporal_Audit --cycles 04_Results/02_Operating_Regime_Analysis --scenario 04_Results/03_OEE_Scenario_Model --aggregates 04_Results/07_Reporting_Audit --out 04_Results/12_Reference_Sensitivity
python reporting-audit-v5/13_Reporting_Figures.py --temporal 04_Results/08_Temporal_Reporting --out 04_Results/13_Reporting_Figures
```

The case-specific reference comparisons use the existing March–May 2026 fit and evaluation support, the original pseudonymous IDs M01–M04, the 154 s case reference, and the previously generated scenario grid. In script 12, strict between-completion spacings are compared with first arrivals and pooled observations; the M02 history is also checked with adjacent positive and zero rows. The latter is a cadence sensitivity, not an assumption that zeros are confirmed completions. A, P, event and piece quality, and score sensitivity are checked on matched common time, including the 60/120/300 s minor-stop alternatives. The weekly figure highlights week 5 for the article case; it is not an anomaly detector. Running these scripts on the existing fictional demo gives fictional results, not the paper's industrial values.

The provisional rules in `reporting_rules.py` are investigation triggers, not universal certification thresholds. Count-based flags may reflect genuine changes in cadence or product mix. Coverage/gap checks establish the observation scope; state/metadata checks require independent evidence for interpretation. The synthetic and industrial exercises serve different purposes.

## 3. Data confidentiality and repository update

Do not upload raw industrial logs, machine-level derived CSVs, industrial figures, or the manuscript until the data owner has authorized the relevant release. This update includes code and explicitly synthetic results only. The manuscript contains selected summaries; their publication still requires approval. Keep the existing private-data exclusions. From the repository root use `git add reporting-audit-v5` (not `git add .`), inspect staged paths, commit and push. The v5 manuscript points to this directory; once pushed, use the actual commit identifier for the archival reference.
