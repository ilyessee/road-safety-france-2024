# Road Safety Data Integration — TP ST2DLDI

Dataset: French annual road safety database — personal-injury road accidents, year 2024 (data.gouv.fr / ONISR, BAAC schema).

## Contents

- `caract-2024.csv`, `lieux-2024.csv`, `usagers-2024.csv`, `vehicules-2024.csv` — raw source data (Bronze layer)
- `TP_Data_Integration_Pipeline.ipynb` — main notebook: data profiling & quality analysis (Part 1), then transformations, star-schema modeling and Medallion architecture (Part 2). Already executed, outputs included.
- `gold/` — Gold layer tables (star schema) exported by the notebook, consumed by the Streamlit app:
  - `fact_accident.csv`, `dim_date.csv`, `dim_location.csv`, `dim_conditions.csv`, `dim_user.csv`, `dim_vehicle.csv`
- `diagrams/` — `medallion.png` (Bronze→Silver→Gold→BI) and `star_schema.png` (Gold star schema)
- `app.py` — Streamlit BI dashboard (consumes the `gold/` tables)

## How to run

Re-run the pipeline (optional, `gold/` is already populated):

```bash
jupyter notebook TP_Data_Integration_Pipeline.ipynb
```

Launch the dashboard:

```bash
pip install streamlit pandas plotly
streamlit run app.py
```

The app has 3 pages (sidebar): **BI Dashboard**, **Medallion Architecture**, **Data Quality**.
