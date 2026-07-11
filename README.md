# Revenue Growth Analytics Engineering

Executable analytics-engineering project covering acquisition, ordered funnel
conversion, dense activity cohorts, recurring-revenue movements, observed
customer value, churn risk, RFM and acquisition efficiency.

## Business questions

- Which channels generate high-quality customers?
- Where does the ordered funnel lose users?
- How do logo activity and retained revenue change by cohort?
- What are MRR, ARR, GRR, NRR, expansion, contraction and churn?
- Which customers are valuable or at risk?
- Which acquisition cohorts produce acceptable observed CAC and ROAS?

## Architecture

```mermaid
flowchart LR
 A[Customers and Events] --> M[Governed Growth Models]
 B[Orders and Subscriptions] --> M
 C[Campaign Spend] --> M
 M --> F[Funnel]
 M --> R[Dense Cohorts]
 M --> S[MRR Movements]
 M --> V[Customer Value and Risk]
 M --> E[Channel Efficiency]
 F --> D[Growth Dashboard Evidence]
 R --> D
 S --> D
 V --> D
 E --> D
```

## Run

```bash
python -m pip install -r requirements.txt
make verify
```

`make verify` removes generated artifacts, regenerates six deterministic source
files, builds six DuckDB marts plus RFM and executive KPIs, runs database and
cross-output reconciliations, renders three evidence images, executes tests and
checks byte-for-byte CSV reproducibility.

## Governed definitions

- Funnel stages require ordered prerequisites.
- Activity retention uses the original acquired cohort as a fixed denominator;
  zero-activity months are materialized.
- New, expansion, contraction and churn MRR are mutually exclusive.
- NRR excludes new MRR.
- Observed customer value is not predictive LTV.
- CAC and ROAS use acquisition-cohort attribution and are not causal estimates.

See [`docs/growth_kpi_dictionary.md`](docs/growth_kpi_dictionary.md) for the
full metric contract.

## Evidence

GitHub Actions regenerates and uploads the CSV marts, validation reports and
three visual summaries. Generated data, DuckDB files and evidence artifacts are
not committed.

## Scope

This is a reproducible synthetic portfolio simulation, not a production company
dataset or a claim of live marketing attribution.
