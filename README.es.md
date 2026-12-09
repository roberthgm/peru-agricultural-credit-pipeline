# AGRO · Clasificación con la Encuesta Nacional Agropecuaria (ENA) – Perú

Proyecto de ciencia de datos que integra la **ENA 2014–2024** con la **ENA 2025** (INEI) para
predecir el **acceso a crédito** de pequeños y medianos productores con **XGBoost**, siguiendo los
métodos de validación reportados en la literatura.

📒 **Todo el procedimiento, en orden y con conteos, decisiones y correcciones:**
[`docs/bitacora_procesamiento.md`](docs/bitacora_procesamiento.md) ·
línea de tiempo tabular para el dashboard: [`docs/linea_tiempo_datos.csv`](docs/linea_tiempo_datos.csv)

## Fuentes de datos (no incluidas en el repositorio)

| Fuente | Contenido | Formato |
|---|---|---|
| `ENA_2014_2024.sav` | 3,843,598 registros · 1,679 variables · 2014–2024 | SPSS |
| `variables_ENA_2014_2024.csv` | Descripción de las 1,679 variables | CSV |
| ENA 2025 (módulos INEI 1893–1913) | 30 tablas por capítulo · ~40,020 unidades agropecuarias | CSV + diccionarios PDF |

> ⚠️ El `ENA_2014_2024.csv` exportado localmente está **incompleto** (solo 2014–2017).
> Usar el `.sav` como fuente original. Los valores perdidos de SPSS aparecen como `-1.797e308`.

Los datos originales se leen desde su ubicación actual (`ENA_2014_2024_descomprimido/`, `1036-Modulo*/`); no se versionan.

## Estructura

```
data/ena.duckdb    base DuckDB (raw · ref · stg · final)
data/etapas/       cada etapa de los datos en orden (01 original → 09 muestra del modelo) · src/11_exportar_etapas.py
data/interim/      Parquet por año (2014–2024) y diccionarios
data/processed/    dataset de modelado y predicciones
data/logs/         salida de cada script
models/            modelo XGBoost entrenado (no versionado)
notebooks/         exploración y visualización
src/               scripts: carga, armonización, variables, modelos
docs/              bitácora, línea de tiempo, diccionario de variables
docs/literatura/   protocolo de búsqueda y artículos seleccionados
reports/           figuras y resultados
```

## Hoja de ruta

- [x] **0. Proyecto** – repositorio, estructura, entorno
- [x] **1a. Carga 2014–2024** – `src/01_sav_a_parquet.py`: `.sav` → `data/interim/ena_2014_2024/ena_AAAA.parquet` (283 MB, 44 min)
- [x] **1b. Carga ENA 2025 y DuckDB** – `src/02_ena2025_duckdb.py`: 30 CSV → `data/ena.duckdb` (234 MB, 5 min)
- [x] **2. Unión** – `src/03_base_productor_anio.py`: `final.productor_anio` (341,211 productor-año × 1,026 cols, 2014–2025) + cobertura de variables
- [ ] ~~**2b. Validación externa**~~ – descartada por decisión del equipo (D07 en la bitácora)
- [x] **3. Problema y variables** – `src/04_dataset_credito.py`: **acceso a crédito**, 35 predictores →
  `final.modelo_credito` / `data/processed/modelo_credito.parquet` · diccionario en [`docs/variables_modelo_credito.csv`](docs/variables_modelo_credito.csv)
- [~] **4. Literatura** – [protocolo](docs/literatura/protocolo_busqueda.md) y [45 artículos verificados](docs/literatura/seleccionados_verificado.csv) (OpenAlex). Pendiente: Scopus y texto completo
- [x] **5. Análisis exploratorio** – `src/05_eda_credito.py` → [`reports/eda/resumen_eda.md`](reports/eda/resumen_eda.md) (tasas ponderadas, poder individual, correlaciones)
- [x] **6. Modelado** – `src/06_modelo_xgboost.py`: XGBoost, prueba 20 % y CV de 5 pliegues agrupadas por conglomerado → [`reports/modelo/resultados_xgboost.md`](reports/modelo/resultados_xgboost.md) · prueba: AUC-ROC 0.816, AUC-PR 0.376, MCC 0.339
- [x] **7. Limpieza profunda y muestra** – `src/07_limpieza_muestra.py`: 8 reglas → 196,566 sin faltantes → **muestra estratificada de 49,837** → [`reports/limpieza`](reports/limpieza/resumen_limpieza.md)
- [x] **8. Selección de variables** – `src/08_seleccion_variables.py`: SHAP + redundancia + curva → **18 predictores** → [`docs/variables_seleccionadas.csv`](docs/variables_seleccionadas.csv)
- [x] **9. Modelo final (v2)** – XGBoost 50k × 18 variables → [`reports/modelo_v2/resultados_xgboost.md`](reports/modelo_v2/resultados_xgboost.md) · prueba: AUC-ROC 0.801, AUC-PR 0.371, MCC 0.313, **calibrado**
- [x] **10. Interpretación** – `src/09_shap_interpretacion.py`: SHAP del modelo final → [`reports/shap/resumen_shap.md`](reports/shap/resumen_shap.md)
- [x] **11. Dashboard** – [abrir](https://claude.ai/artifact/Jca5wtfNZELQpz8twFk44q) · código en [`dashboard/`](dashboard/) · datos con `src/10_exportar_dashboard.py` (solo agregados)
- [x] **12. Dashboard Plotly Dash** – `python app/app.py` → http://127.0.0.1:8050 · [`app/`](app/)
- [x] **13. Informe LaTeX** – [`informe/informe_credito_ena.tex`](informe/informe_credito_ena.tex) · PDF de 5 páginas · guía de interpretación del dashboard: [`informe/guia_interpretacion_dashboard.tex`](informe/guia_interpretacion_dashboard.tex) (16 páginas)
- [ ] **14. Comparación con la literatura** – al recuperar Scopus y los textos completos

## Base de datos `data/ena.duckdb`

| Esquema.tabla | Contenido |
|---|---|
| `raw.<tabla>` (30) | Cada CSV de la ENA 2025 tal cual + columna `TABLA` |
| `raw.ena_2014_2024` | Vista sobre los Parquet 2014–2024 (no duplica datos) |
| `ref.variables_2014_2024`, `ref.etiquetas_2014_2024` | Diccionarios del `.sav` |
| `ref.tablas_2025` | Inventario: filas, productores y nivel de cada tabla 2025 |
| `ref.tipos_2025` | Tipo asignado a cada columna 2025 y el motivo |
| `final.ena_2025_apilada` | **2,445,214 filas × 1,330 cols** · las 30 tablas apiladas (mismo formato que 2014–2024) |
| `final.productor_anio` | **341,211 filas × 1,026 cols** · **base unida 2014–2025, una fila por productor y año** (ver abajo) |
| `ref.cobertura_variables_ancha` | % de productores con dato por variable y año (+ etiqueta): para elegir variables |
| `ref.clasificacion_variables` | Cada variable: nivel productor o varias filas, y el motivo |
| `ref.llaves_excluidas` | Llaves que no entran en la base y por qué |
| `ref.anclas_capitulos` | Columna usada para contar registros de cada capítulo multi-fila |
| `final.ena_2025_productor` | **41,164 filas × 860 cols** · una fila por productor: carátula + capítulos 100A_01, 100B_01, 300, 500–1000 + conteo `N_<TABLA>` de los capítulos con varias filas |

```python
import duckdb
con = duckdb.connect("data/ena.duckdb", read_only=True)
con.sql("SELECT REGION, sum(FACTOR_PRODUCTOR) FROM final.ena_2025_productor WHERE RESFIN = 1 GROUP BY 1")
```

## Base unida `final.productor_anio`

| Año | Productores | Expandidos (`FACTOR_EXP`) |
|---|---|---|
| 2014 | 27,081 | 2.25 M |
| 2015–2019 | 28,034–29,533 | 2.19–2.25 M |
| 2021 | 28,030 | 2.32 M |
| 2022 | 30,293 | 2.24 M |
| 2023 | 30,537 | 2.48 M |
| 2024 | 39,153 | 2.37 M |
| 2025 | 40,054 | 2.51 M |

- `K_PROD`: llave del productor (`C…` diseño por conglomerados 2014–2022, `S…` marco de áreas 2023–2025).
  No sirve para seguir al mismo productor entre años (no es panel).
- `FACTOR_EXP`: factor de expansión unificado. `DISENO`: diseño muestral del año.
- 1,002 variables de nivel productor (un valor por productor) + `N_<CAPITULO>`: nº de registros en los
  capítulos de varias filas (cultivos, miembros del hogar, especies pecuarias, etc.). `NULL` = el capítulo no existe ese año.
- Entra un productor solo si tiene datos del cuestionario principal; para modelar, filtrar además `RESFIN = 1`.
- Variables con dato en los 11 años: 274; en 10 años: 211. Revisar `ref.cobertura_variables_ancha` antes de elegir predictores.

## Dataset de modelado: acceso a crédito

- **Objetivo** `ACCESO_CREDITO` = 1 si solicitó **y** obtuvo crédito en los últimos 12 meses (P901 = 1 y P902 = 1);
  0 si no solicitó o le fue denegado.
- **Población**: pequeños y medianos productores (`CODIGO = 1`), encuesta completa, años **2016, 2017, 2019, 2022–2025**.
  - 2021 no tiene el capítulo 900 (cuestionario COVID; verificado: 0 de 40 variables financieras con datos).
  - 2014, 2015 y 2018 no tienen superficie en hectáreas, experiencia ni nº de parcelas.
- **217,535 productores · 24,455 con crédito (11.2 %; 8.4–11.7 % ponderado por año).**
- **35 predictores** en 8 grupos: productor (5), hogar (2), tierra (5), tecnología y riego (7), mercado (5),
  pecuario (2), servicios y capital social (6), contexto (3). `GRUPO_CV` = conglomerado/segmento para CV agrupada.
- **Sin fuga**: se excluye todo el capítulo 900 y P805_5. Montos en soles → sí/no (inflación).
- **Cuidado al validar**: desde 2023 cambia el diseño muestral; la superficie mediana se duplica
  (1.5–1.7 ha → 3.0–3.6 ha) y `N_PARCELAS` cambia de definición. Una partición temporal 2016–2022 vs 2023–2025
  mezcla este cambio con el desempeño del modelo.

## Llaves de unión y diseño muestral

| Años | Llave del productor | Factor de expansión | Productores en muestra | Expandidos |
|---|---|---|---|---|
| 2014–2022 | `ANIO + CONGLOMERADO + NSELUA + UA` | `FACTOR` | ~27–30 mil | ~2.25 M |
| 2023–2024 | `ANIO + NSEGM + ID_PROD + UA` | `FACTOR_PRODUCTOR` | 31–40 mil | ~2.4 M |
| 2025 | `ANIO + NSEGM + ID_PROD + UA` | `FACTOR_PRODUCTOR` | ~40 mil | — |

## Hallazgos de la Fase 1 (a revisar en la armonización)

- **No hay 2020** (la ENA no se levantó por la pandemia).
- **Cambio de diseño muestral en 2023**: pasa de conglomerados al marco de áreas (`NSEGM`), igual que 2025.
  2023–2025 son directamente comparables; 2014–2022 requieren equivalencias.
- **2021 resuelto**: 40,855 llaves del capítulo 200C (derivados agrícolas) no enlazan con ningún productor
  (solo 2 coinciden normalizando ceros). Se excluyen; quedan 28,030 productores (2.32 M expandidos), en línea con otros años.
- **2021 no tiene el capítulo 900 (crédito)** ni el 600 (inocuidad): considerarlo al elegir la variable objetivo.
- El nº de especies pecuarias por productor cambia de definición (≈5 en 2015–2019, ≈2.3 desde 2021).
- La base trae **varias filas por productor** (una por cultivo/parcela/registro: 7–21 por productor).
- Algunos nombres vienen truncados en la fuente INEI (p. ej. `AMAZON`): unir por códigos (`CCDD`), no por nombres.
- Diccionarios exportados en `data/interim/ref/` (1,679 variables, 2,577 etiquetas de valor).
- **2025 usa los mismos nombres de variables**: 1,324 de 1,329 columnas existen en 2014–2024 (solo 5 nuevas).
- `ESTRATO` y `P229D_UM_COD` en 2025 son códigos con cero inicial (texto); en 2014–2024 son numéricos → convertir al unir.
- 2025: solo `RESFIN = 1` (40,013 productores, 2.51 M expandidos) tiene el cuestionario completo;
  la carátula incluye 1,151 unidades rechazadas/ausentes/no ubicadas.
