# Agricultural Credit Access in Peru — Data Pipeline (Python)

End-to-end data pipeline that integrates **10+ years of Peru's National Agricultural Survey (ENA 2014–2025, INEI)**
and trains an **XGBoost** model to predict access to credit for small and medium farmers.
Companion of the R study [peru-agricultural-credit-ml-r](https://github.com/roberthgm/peru-agricultural-credit-ml-r).

## Highlights
- **Scale:** 3,843,598 records × 1,679 variables (SPSS) + 30 ENA 2025 tables, loaded into **DuckDB** (raw → ref → stg → final layers).
- **Harmonization:** 341,211 farmer-year rows × 1,026 columns (2014–2025).
- **Modeling dataset:** credit access target with 35 predictors and a documented variable dictionary.
- **Decision log:** every cleaning rule and decision is recorded in `docs/bitacora_procesamiento.md`.
- Literature protocol with 45 verified papers (OpenAlex), EDA reports, trained model and a dashboard app.

## Structure
| Path | Content |
|---|---|
| `src/` | Numbered pipeline scripts: load, harmonize, features, models |
| `app/`, `dashboard/` | Interactive app and dashboard |
| `models/` | Trained XGBoost model |
| `reports/` | Figures and results |
| `docs/` | Decision log, data timeline, variable dictionary, literature |
| `informe/` | Report |

Raw INEI microdata (≈47 GB) is not included; see `README.es.md` for sources.

## Stack
Python · DuckDB · pandas · XGBoost · Parquet

---
*Code comments, notebooks and reports are in Spanish. Spanish documentation: [README.es.md](README.es.md).*
