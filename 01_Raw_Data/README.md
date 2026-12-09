# Synthetic demonstration data

All CSV files in this directory are fictional, generated independently of the original industrial records using `generate_synthetic_data.py` (seed 817203). Machine identifiers, alarm numbers, timings, production counts and quality outcomes are simulated. The calendar and file schemas match the notebook configuration for compatibility; the data are not intended to match the study's observations or results.

The dataset includes 4 fictional machines over March–August 2026, 22 machine-months, and 66 semicolon-delimited CSV files. Each available machine-month has machine-state, part-counter and alarm records. Two machine-months are deliberately omitted (M04 April and M03 August). Test cases include duplicate and conflicting state observations, microstops and longer stops, zero-only counter sequences, simultaneous good/rejected piece flags for distinct positions, events outside machining, events at state boundaries, Sunday records, and malformed alarm rows. These are demonstration cases, not estimates of real event frequencies.

Run the five notebooks in their numerical order from the project root or `03_notebooks`. Results are generated in `04_Results`. To regenerate the same data, place the generator in a separate empty project directory and run `python generate_synthetic_data.py`. The generator refuses to overwrite an existing CSV dataset.

**Do not interpret the generated results as those of the associated industrial study.** The synthetic data demonstrate computational execution, not numerical reproduction of the published case study. The original industrial records are not included.
