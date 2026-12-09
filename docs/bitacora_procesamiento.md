# Bitácora de procesamiento de datos · ENA 2014–2025 → acceso a crédito

Registro cronológico de todo lo realizado con los datos: qué entró, qué se hizo, qué salió,
cómo se verificó y qué decisiones se tomaron. La versión tabular (para el dashboard) está en
[`linea_tiempo_datos.csv`](linea_tiempo_datos.csv).

- **Fuente:** INEI · Encuesta Nacional Agropecuaria (ENA) 2014–2024 (archivo SPSS consolidado) y ENA 2025 (21 módulos).
- **Herramientas:** Python 3.13 · pyreadstat · pyarrow · DuckDB 2.0 · pandas · scikit-learn · XGBoost 3.4 · SHAP.
- **Repositorio:** `ROBERTHGONZALES/agro-ena` (privado). Cada fase es un commit; cada paso es un script en `src/`.
- **Fecha de procesamiento:** 12–13 de noviembre de 2026.

---

## Flujo de los datos

```mermaid
flowchart TD
    A["ENA_2014_2024.sav<br/>3,843,598 filas × 1,679 var<br/>14.7 GB"] -->|"01 · pyreadstat por bloques"| B["Parquet por año<br/>10 archivos · 283 MB"]
    C["ENA 2025<br/>21 módulos · 30 CSV<br/>2,445,214 filas"] -->|"02 · DuckDB"| D[("ena.duckdb")]
    B -->|"vista raw.ena_2014_2024"| D
    D -->|"03 · unión y agregación<br/>por productor-año"| E["final.productor_anio<br/>341,211 × 1,026"]
    E -->|"04 · objetivo + 35 predictores"| F["final.modelo_credito<br/>217,535 productores"]
    F -->|"05 · análisis exploratorio"| G["reports/eda"]
    F -->|"06 · XGBoost v1 + CV agrupada"| H["reports/modelo (v1)"]
    F -->|"07 · limpieza profunda + muestra"| J["modelo_credito_50k<br/>49,837 productores"]
    J -->|"08 · selección SHAP"| K["18 predictores"]
    K -->|"06 · XGBoost v2"| L["reports/modelo_v2 · modelo final"]
    L -->|"09 · SHAP"| M["reports/shap"]
    M -->|"10 · exportar agregados"| I["Dashboard"]
```

## Embudo de registros

| Paso | Registros | Qué se quita / transforma |
|---|---|---|
| Datos originales 2014–2024 | 3,843,598 filas | Varias filas por productor (una por cultivo, parcela, miembro…) |
| Datos originales 2025 | 2,445,214 filas | 30 tablas apiladas |
| Productor-año (2014–2025) | **341,211** | Agrupado a 1 fila por productor y año; −45,286 llaves sin cuestionario principal o incompletas |
| Encuesta completa (`RESFIN = 1`) | 340,804 | −407 incompletas |
| Años del modelo (2016, 2017, 2019, 2022–2025) | 228,310 | −2014, 2015, 2018 (sin superficie en ha) y −2021 (sin capítulo de crédito) |
| Pregunta de crédito respondida | 224,782 | −3,528 sin P901 |
| Pequeños y medianos productores (`CODIGO = 1`) | **217,535** | −7,247 grandes productores/empresas |
| Con acceso a crédito | 24,455 (11.2 %) | Variable objetivo (modelo v1) |
| Limpieza profunda (8 reglas) | 196,566 | −20,969 inconsistentes o incompletos; sin faltantes |
| Muestra estratificada | **49,837** | Año × región, conglomerados completos; 5,935 con crédito (11.9 %) |
| Entrenamiento / prueba (modelo final) | 39,868 / 9,969 | Partición fija por conglomerado |

---

## Fase 0 · Proyecto y exploración inicial — 12/11/2026 18:23

**Entrada:** carpeta `AGRO` en disco externo (NTFS): 21 carpetas `1036-Modulo1893…1913` (ENA 2025) y
`ENA_2014_2024_descomprimido/` (47 GB: `.sav`, `.csv`, diccionario de variables).

**Hallazgos de la inspección**
- La ENA 2025 viene en **21 módulos con 30 tablas CSV** (~600 MB), cada una con su diccionario PDF y los cuestionarios.
- El `ENA_2014_2024.csv` (35 GB) estaba **incompleto**: 985,771 filas (solo 2014–2017, y 2017 cortado en 255,337),
  frente a **3,843,598** casos que declara el `.sav`. Había además un archivo temporal de PSPP (`.savtmp…`) de una conversión interrumpida.
- En el CSV, los valores perdidos de SPSS aparecían como `-1.7976931348623157e+308`.

**Decisiones**
- Usar el `.sav` como única fuente de 2014–2024 (el CSV se descarta).
- Trabajar con **DuckDB** (SQL analítico en un solo archivo) por recomendación del ingeniero de usar base de datos:
  PostgreSQL admite máx. 1,600 columnas (hay 1,679) y MySQL limita el tamaño de fila; SQLite es lento para análisis por columnas.
- Repositorio privado en GitHub; los datos no se versionan (`.gitignore`).

---

## Fase 1a · Conversión `.sav` → Parquet — 12/11/2026 18:30–19:18

**Script:** `src/01_sav_a_parquet.py` · **Log:** `data/logs/01_sav_a_parquet.log` · **Duración:** 44 min

| Entrada | Proceso | Salida |
|---|---|---|
| `ENA_2014_2024.sav` (3,843,598 × 1,679) | Lectura por bloques de 200,000 filas; perdidos SPSS → NULL; textos vacíos → NULL; esquema fijo (1,461 numéricas, 218 texto) | `data/interim/ena_2014_2024/ena_AAAA.parquet` (10 archivos, 283 MB) |
| Metadatos del `.sav` | Exportación de diccionarios | `ref/ena_2014_2024_variables.parquet` (1,679) y `…etiquetas_valor.parquet` (2,577) |

**Problemas y soluciones**
- El `.sav` declara UTF-8 pero `pyreadstat` fallaba con "invalid byte sequence" → se lee como latin1 y se reconstruye cada texto como UTF-8
  (con recorte de bytes si SPSS truncó una tilde). Resultado: 0 textos requirieron reparación.
- `read_file_in_chunks` releía los metadatos sin la codificación → se fija con `functools.partial`.
- Saltar filas en un `.sav` comprimido cuesta ~40 s por millón → bloques de 200,000 para equilibrar memoria y tiempo.

**Verificación:** 3,843,598 filas leídas = esperadas · un solo esquema en los 10 años · productores expandidos ≈ 2.25 M/año (coherente con el CENAGRO).

**Filas por año:** 2014: 196,962 · 2015: 251,795 · 2016: 281,677 · 2017: 284,751 · 2018: 368,718 · 2019: 366,615 ·
2021: 374,116 · 2022: 291,667 · 2023: 582,748 · 2024: 844,549. **No hay 2020** (la ENA no se levantó por la pandemia).

**Hallazgos**
- **Cambio de diseño muestral en 2023**: 2014–2022 usan conglomerados (`CONGLOMERADO + NSELUA + UA`, factor `FACTOR`);
  2023–2025 usan marco de áreas (`NSEGM + ID_PROD + UA`, factor `FACTOR_PRODUCTOR`).
- 2021 mostraba 68,885 "productores" (≈2.3× otros años) → se investiga en la Fase 2.
- Algunos nombres vienen truncados desde el INEI (p. ej. `AMAZON`) → las uniones se hacen por códigos.

---

## Fase 1b · ENA 2025 en DuckDB — 12/11/2026 19:20–20:08

**Script:** `src/02_ena2025_duckdb.py` · **Log:** `data/logs/02_ena2025_duckdb.log` · **Duración:** 5 min

| Entrada | Proceso | Salida |
|---|---|---|
| 30 CSV de 2025 | Carga como texto; tipo final según 2014–2024 (numérica si todos los valores convierten y no hay ceros iniciales) | `raw.<tabla>` × 30 |
| 30 tablas | Apilado `UNION ALL BY NAME`, insertando tabla por tabla | `final.ena_2025_apilada` (2,445,214 × 1,330) |
| Tablas de una fila por productor | Unión por `NSEGM + ID_PROD + UA` + conteo de registros de las tablas multi-fila | `final.ena_2025_productor` (41,164 × 860) |

**Verificación:** suma de filas de las 30 tablas = filas apiladas (2,445,214) · 41,164 llaves únicas sin duplicados ·
suma de control `P117_SUP_ha` idéntica en CSV y base (1,002,015.46 ha) · 40,013 productores completos = 2.51 M expandidos.

**Hallazgos**
- Se confirmó que la base 2014–2024 del INEI es **apilada** (cada fila viene de una tabla de capítulo), igual que se armó 2025.
- **1,324 de las 1,329 columnas de 2025 existen con el mismo nombre en 2014–2024** (solo 5 nuevas).
- `ESTRATO` y `P229D_UM_COD` son códigos con cero inicial en 2025 (`030231003`) → se mantienen como texto.

**Problema:** apilar y ordenar 2.4 M × 1,330 de una vez agotó la memoria (18 GB) → límite de 8 GB, disco temporal e inserción por tabla.

---

## Fase 2 · Unión 2014–2025 en una fila por productor-año — 12/11/2026 20:10–21:17

**Script:** `src/03_base_productor_anio.py` · **Log:** `data/logs/03_base_productor_anio.log` · **Duración:** ~7 min (+32 min la primera clasificación)

### 2.1 Investigación de 2021
- Las 68,885 llaves de 2021 se separaron en 27,185 con cuestionario principal y **41,700 solo con registros del capítulo 200C**
  (derivados agrícolas) cuya llave **no enlaza con ningún productor** (solo 2 coinciden normalizando ceros).
- Regla adoptada: **un productor entra si tiene datos del cuestionario principal** (P103, P110_1, P701, P1001A_1 o P1100).
  Resultado 2021: 28,030 productores y 2.32 M expandidos, en línea con los demás años.
- En los demás años, las llaves excluidas son unidades no entrevistadas (rechazo, ausente) o registros parciales.
- **Total excluido:** 45,280 llaves sin cuestionario principal + 6 llaves incompletas → `ref.llaves_excluidas`.

### 2.2 Clasificación de variables
Para cada una de las 1,683 variables y cada año se midió cuántos productores tienen **más de un valor distinto**
(`stg.multivalor`). Se combinaron dos criterios: estructura en 2025 y comportamiento en los datos.

| Nivel | Variables | Tratamiento |
|---|---|---|
| Productor (tabla 2025 de 1 fila por productor) | 819 | `max()` (valor único) |
| Productor (solo 2014–2024, ≤0.5 % multivalor) | 169 | `max()` |
| Productor (en varias tablas 2025, ≤0.5 % multivalor) | 15 | `max()` |
| Varias filas (cultivo, parcela, animal…) | 661 | Se resumen como `N_<CAPÍTULO>` (19 conteos con columna ancla) |
| Sin datos | 19 | Se omiten |

`LATITUD`/`LONGITUD` se promedian (en el diseño antiguo variaban por segmento).

### 2.3 Construcción
| Entrada | Proceso | Salida |
|---|---|---|
| `stg.apilada_2014_2025` (vista que une ambas bases; `ESTRATO`, `P229D_UM_COD` → texto) | Llave `K_PROD`, factor unificado `FACTOR_EXP`, agrupación por año | `final.productor_anio` (**341,211 × 1,026**) |
| Idem | % de productores con dato por variable y año | `ref.cobertura_variables` / `_ancha` |

**Correcciones durante la validación**
- El conteo de cultivos (`P217_SUP_ha`) daba 0 en 2014, 2015 y 2018 → se cambió el ancla a `P205_N`, que existe 2014–2025 y en 2025 coincide exactamente con las filas de CAP200AB (158,747).
- Los conteos daban 0 en años donde el capítulo no existía → ahora son **NULL** ("no se preguntó" ≠ "cero registros").

**Verificación:** 341,211 productor-año únicos · controles 2025 idénticos a las tablas originales (cultivos 158,747; miembros del hogar 98,677; completos 40,013).
**Cobertura:** 274 variables con datos en los 11 años; 211 en 10 años.

**Decisión:** no se hará la validación externa contra cifras publicadas por el INEI (decisión del equipo).

---

## Fase 3 · Variable objetivo y selección de variables — 12/11/2026 21:20–21:37

**Script:** `src/04_dataset_credito.py` · **Diccionario:** [`variables_modelo_credito.csv`](variables_modelo_credito.csv)

### 3.1 Variable objetivo
`ACCESO_CREDITO` = 1 si **solicitó y obtuvo** crédito en los últimos 12 meses (P901 = 1 y P902 = 1);
0 si no solicitó o le fue denegado. Ningún productor que solicitó tiene vacío P902.

**Verificación de 2021:** de 40 variables financieras del diccionario, **ninguna** tiene datos en 2021 (solo P805_5,
acceso a crédito vía la asociación, que no mide acceso individual). Las 45 variables exclusivas de 2021 son del
cuestionario COVID (bonos, cobertura de celular e internet). → **2021 se excluye del modelo.**

### 3.2 Población y años
| Decisión | Motivo |
|---|---|
| Años 2016, 2017, 2019, 2022, 2023, 2024, 2025 | 2014, 2015 y 2018 no tienen superficie en ha, experiencia ni nº de parcelas; incluirlos obligaría a imputar años enteros |
| Solo pequeños y medianos productores (`CODIGO = 1`) | Los grandes productores/empresas no están en la muestra 2022–2023 y distorsionaban los promedios (superficie media 34 ha → 8 ha en 2022) |

### 3.3 Variables construidas (35 predictores en 8 grupos)
Productor (5) · hogar (2) · tierra (5) · tecnología y riego (7) · mercado (5) · pecuario (2) · servicios (6) · contexto (3).
Las características del productor (edad, sexo, educación, lengua) se toman del miembro del hogar con parentesco = "Productor/a" (P1102 = 1).

**Problemas y soluciones**
- La superficie en partes entera/decimal (`P217_SUP_1/2`) está en **unidades locales** (yugadas, topos), no en hectáreas
  → se usan solo las variables `_ha` (de ahí la exclusión de 2014, 2015 y 2018).
- `TIENE_PECUARIO` daba 1 para todos: `P401A` registra una fila por especie aunque el productor no la tenga
  → se cuentan solo especies con animales (`P402A` o `P404A` > 0). Resultado: 70–78 %.
- Montos en soles → convertidos a sí/no por la inflación (mediana del arriendo: 542 → 2,000 soles entre 2016 y 2025).
- `SEXO_MUJER` y demás binarias se nombran por la categoría codificada como 1 (convención de variables dummy); no hay `SEXO_HOMBRE` (redundante).

**Control de fuga de información:** se excluye todo el capítulo 900 (fuente y uso del crédito) y P805_5.

**Salida:** `final.modelo_credito` y `data/processed/modelo_credito.parquet` · **217,535 productores · 24,455 con crédito (11.2 %)**.

**Advertencia registrada:** desde 2023 (nuevo diseño) la superficie mediana se duplica (≈1.6 → 3.2 ha) y `N_PARCELAS` cambia de definición.

---

## Fase 4 · Revisión de literatura — 12/11/2026 21:40–23:12

**Documentos:** [`literatura/protocolo_busqueda.md`](literatura/protocolo_busqueda.md) · [`literatura/seleccionados_verificado.csv`](literatura/seleccionados_verificado.csv)

- Protocolo con 6 bloques de conceptos, 5 ecuaciones de búsqueda (E1–E5), criterios de inclusión/exclusión y flujo tipo PRISMA.
- **Scopus no estuvo disponible** (acceso institucional en modo Preview; caso reportado a soporte). La búsqueda se hizo en
  OpenAlex con ecuaciones simplificadas: 17 consultas, ≈1,320 registros revisados por título → ≈150 candidatos → 44 evaluados por resumen → **45 seleccionados**
  (A núcleo 20 · B scoring 10 · C metodológicos 4 · D contexto Perú/LatAm 11).
- **Verificación:** los 45 DOI existen en OpenAlex; título, primer autor y año coinciden; se completaron 4 autores marcados "por verificar".
- **Pendiente:** búsqueda en Scopus cuando se recupere el acceso; extracción desde texto completo (validación sin dato en 22 de 45 artículos).

---

## Fase 5 · Análisis exploratorio — 12/11/2026 23:15–23:43

**Script:** `src/05_eda_credito.py` · **Resultado:** [`../reports/eda/resumen_eda.md`](../reports/eda/resumen_eda.md)

- Tasas **ponderadas** con `FACTOR_EXP`. Acceso a crédito: 11.7 % (2016) → 8.4 % (2022) → 9.8 % (2025). Desbalance 1 : 7.9.
- Brechas: Costa 19.8 % vs Sierra 6.8 % · superior 15.7 % vs sin nivel 2.9 % · hombre 10.8 % vs mujer 7.1 % ·
  asociado 25.3 % vs 8.6 % · asistencia técnica 27.2 % vs 8.8 %. Puno: 6.6 %.
- Mayor poder individual: superficie cosechada (AUC 0.70), departamento (0.64), % de cultivos vendidos, región y fertilizantes (≈0.63).
- 10 pares de predictores con |Spearman| ≥ 0.5 (máx. 0.85: vende cultivos / % vendidos).

**Corrección:** el AUC individual de `REGION` y `DEPARTAMENTO` se calculaba con el código numérico → se usa la tasa de cada categoría.

---

## Fase 6 · Modelado — 12/11/2026 23:45 → 13/11/2026 00:41

**Script:** `src/06_modelo_xgboost.py` · **Resultados:** `reports/modelo/resultados_xgboost.md`

### Decisión del algoritmo
Se evaluaron regresión logística, Random Forest, XGBoost, LightGBM, CatBoost, SVM, KNN, Naive Bayes y redes neuronales
según las características de los datos (tabulares, 217 mil filas, desbalance, faltantes, no linealidad, correlación, necesidad de SHAP).
**Indicación del ingeniero: usar un solo algoritmo → XGBoost**, por manejar faltantes y desbalance de forma nativa,
capturar no linealidades e interacciones, aceptar pesos, ser el más usado en la literatura reciente y permitir SHAP exacto.

### Diseño de validación
| Elemento | Decisión |
|---|---|
| Prueba | 20 % separado al inicio con `StratifiedGroupKFold` por conglomerado (sin solapamiento de grupos) |
| Ajuste de hiperparámetros | Búsqueda aleatoria (40 combinaciones) con CV de 5 pliegues agrupada y estratificada; métrica AUC-PR |
| Desbalance | `scale_pos_weight` ∈ {1, √ratio, ratio} como hiperparámetro; sin SMOTE (evita fuga) |
| Umbral | Máximo F1 en predicciones fuera de muestra de la CV (nunca en la prueba) |
| Referencia | Clasificador trivial que predice la prevalencia |
| Factor de expansión | No se usa para entrenar; métricas ponderadas adicionales en la prueba |
| Métricas | AUC-ROC, AUC-PR, balanced accuracy, F1, precisión, recall, especificidad, MCC, kappa, Brier, log-loss |

**Prueba piloto** (muestra de 20,000, 3 combinaciones): AUC-ROC 0.79 · AUC-PR 0.36 (referencia 0.11) · MCC 0.32.

### Resultados — 12/11/2026 23:50 → 13/11/2026 00:41 (51 min)

- **Datos:** entrenamiento 174,031 productores (24,347 conglomerados) · prueba 43,504 (6,107 conglomerados, sin solapamiento) · prevalencia 11.2 % en ambos.
- **Búsqueda:** 40 combinaciones × 5 pliegues = 200 entrenamientos. AUC-PR en CV entre 0.317 y 0.362; las 8 mejores
  quedan prácticamente empatadas (0.360–0.362) → meseta, el resultado no depende de una combinación afortunada.
- **Hiperparámetros elegidos:** `max_depth` 8 · `n_estimators` 352 · `learning_rate` 0.020 · `min_child_weight` 39.6 ·
  `subsample` 0.79 · `colsample_bytree` 0.95 · `gamma` 3.03 · `reg_lambda` 0.23 · `scale_pos_weight` 2.81. Umbral (máx. F1 OOF): **0.423**.

| Métrica (prueba) | XGBoost (umbral 0.423) | Referencia trivial |
|---|---|---|
| AUC-ROC | **0.816** | 0.500 |
| AUC-PR | **0.376** | 0.112 |
| Balanced accuracy | 0.696 | 0.500 |
| F1 (con crédito) | 0.420 | 0.000 |
| Precisión / Recall (con crédito) | 0.359 / 0.506 | 0 / 0 |
| Especificidad | 0.886 | 1.000 |
| MCC | 0.339 | 0.000 |
| Brier | 0.099 | 0.100 |

- **Estabilidad:** CV de 5 pliegues AUC-ROC 0.811 ± 0.004 · AUC-PR 0.362 ± 0.007 · MCC 0.328 ± 0.010.
  La prueba (0.816 / 0.376 / 0.339) coincide con la CV → sin optimismo por fuga ni por selección.
- **Sobreajuste moderado:** AUC-PR en entrenamiento 0.47 vs 0.36 en CV.
- **Por año (prueba):** AUC-ROC entre 0.796 (2019) y 0.832 (2023); el cambio de diseño de 2023 no degrada el modelo.
- **Por región (prueba):** Costa AUC-PR 0.48 (prevalencia 20 %) · Sierra 0.29 (7.6 %) · Selva 0.31 (12.5 %).
- **Matriz de confusión (prueba):** detecta 2,473 de 4,890 productores con crédito (50.6 %); de los 6,884 que predice con crédito, 35.9 % lo tiene.
- **Ponderar la clase minoritaria no mejora el ordenamiento:** mejor AUC-PR CV con `scale_pos_weight` 1 = 0.3614; 2.81 = 0.3617; 7.90 = 0.3599.

**Hallazgo — calibración:** con `scale_pos_weight` = 2.81 las probabilidades están **sobreestimadas**
(p. ej. decil con probabilidad media 0.64 → 42 % real con crédito) y el Brier (0.099) apenas mejora al trivial (0.100).
La clasificación y el ordenamiento son válidos, pero las probabilidades no deben leerse como probabilidades reales
sin recalibrar o sin usar la configuración equivalente con `scale_pos_weight` = 1 (empatada en AUC-PR).

---

## Fase 7 · Limpieza profunda y muestra estratificada de 50,000 — 13/11/2026

**Script:** `src/07_limpieza_muestra.py` · **Log:** `data/logs/07_limpieza_muestra.log` ·
**Resultado:** [`../reports/limpieza/resumen_limpieza.md`](../reports/limpieza/resumen_limpieza.md)

**Motivo:** indicación de trabajar con menos variables (~20) y con no más de 50,000 registros, previa limpieza más profunda.

### 7.1 Reglas de limpieza (en orden)

| Código | Regla | Eliminados | (con crédito) | Quedan |
|---|---|---|---|---|
| — | Dataset de modelado inicial | — | — | 217,535 |
| L1 | Edad < 18 o > 100 años | 15 | 0 | 217,520 |
| L2 | Experiencia > edad − 10 (actividad independiente antes de los 10 años) | 1,644 | 145 | 215,876 |
| L3 | Superficie total faltante | 1,385 | 89 | 214,491 |
| L4 | Superficie total > 500 ha (atípico para pequeños/medianos) | 273 | 34 | 214,218 |
| L5 | Superficie cosechada > 3 × superficie total | 140 | 35 | 214,078 |
| L6 | Sin cultivos cosechados ni animales (sin producción en el periodo) | 9,685 | 446 | 204,393 |
| L7 | 3 o más predictores faltantes (capítulos sin responder) | 2,980 | 252 | 201,413 |
| T1 | % cultivos con riego = 0 si no tiene cultivos (4,297 valores; faltante estructural) | 0 | 0 | 201,413 |
| L8 | Cualquier faltante restante | 4,847 | 341 | **196,566** |

**Dataset limpio:** 196,566 productores, **sin ningún faltante** en los 35 predictores (−20,969; −9.6 %). No se imputó nada.

### 7.2 Muestra estratificada
- Estratos: año × región natural (21). Asignación proporcional. Se muestrean **conglomerados completos** al azar dentro de cada estrato.
- `FACTOR_EXP_MUESTRA` = `FACTOR_EXP` × (expandido del estrato limpio / expandido de la muestra en el estrato).
- **Muestra: 49,837 productores** · 7,491 conglomerados · 5,935 con crédito (11.9 %).
- **Partición fija** (columna `CONJUNTO`): entrenamiento 39,868 · prueba 9,969, sin conglomerados compartidos.

| Año | 2016 | 2017 | 2019 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|---|---|
| Limpio | 25,324 | 24,973 | 24,871 | 26,784 | 26,750 | 33,690 | 34,174 |
| Muestra | 6,362 | 6,235 | 6,408 | 6,788 | 6,795 | 8,568 | 8,681 |

**Verificación de representatividad (población limpia → muestra):** acceso a crédito ponderado 10.10 % → 10.13 % ·
Sierra 58.4 % → 58.5 % · edad media 54.96 → 54.92 · mujeres 26.7 % → 26.5 % · asociados 7.3 % → 7.2 % ·
asistencia técnica 5.7 % → 5.5 % · venden cultivos 70.2 % → 70.3 %. Entrenamiento y prueba también coinciden.

---

## Fase 8 · Selección de variables (35 → 18) — 13/11/2026

**Script:** `src/08_seleccion_variables.py` · **Log:** `data/logs/08_seleccion_variables.log` ·
**Resultado:** [`variables_seleccionadas.csv`](variables_seleccionadas.csv) · [`../reports/seleccion/resumen_seleccion.md`](../reports/seleccion/resumen_seleccion.md)

**Solo con el conjunto de entrenamiento (39,868).** La prueba no se usa.

1. **Importancia SHAP:** XGBoost (500 árboles, profundidad 6, tasa 0.03, `scale_pos_weight` 1) en CV de 5 pliegues agrupada;
   media de |SHAP| sobre cada validación (contribuciones exactas de XGBoost), promediada en los 5 pliegues.
2. **Redundancia (|Spearman| ≥ 0.70):** se elimina la de menor importancia de cada par →
   EXPERIENCIA (con EDAD, 0.72) · PAGA_AGUA_RIEGO y COMISION_REGANTES (con PCT_CULTIVOS_RIEGO, 0.71) ·
   VENDE_CULTIVOS (con PCT_CULTIVOS_VENDIDOS, 0.81) · TIENE_PECUARIO (con N_ESPECIES_PECUARIAS, 0.73).
3. **Curva por número de variables** (AUC-PR CV): 5 → 0.304 · 10 → 0.322 · 15 → 0.340 · **18 → 0.342** · 20 → 0.340 · 25 → 0.341 · 30 → 0.339 · 35 → 0.343.
   La curva se estabiliza desde 15; dentro del rango pedido (18–21) el mejor es **k = 18**.

**18 predictores seleccionados** (en orden de importancia):
superficie cosechada · departamento · edad · tamaño del hogar · usa fertilizantes · educación · usa plaguicidas ·
superficie total · % cultivos con riego · % cultivos vendidos · región · vende a mercados regionales/Lima · asociado ·
arrienda tierra · capacitación · nº de parcelas · nº de especies pecuarias · usa información de precios.

**Fuera por baja importancia (12):** nº de cultivos, lengua nativa, asistencia técnica, abonos, sexo (puesto 26),
vive en la parcela, vende a agroindustria/exterior, análisis de suelo, riego tecnificado, minería cerca, certificación, paga asistencia técnica.
La brecha por sexo observada en el exploratorio (10.8 % vs 7.1 %) queda explicada por superficie, educación y demás variables.

---

## Fase 9 · Modelo XGBoost v2 (50k, 18 variables) — 13/11/2026 · modelo final

**Comando:** `python src/06_modelo_xgboost.py --datos data/processed/modelo_credito_50k.parquet --variables docs/variables_seleccionadas.csv --spw 1 --salida reports/modelo_v2 --nombre xgb_credito_v2`
· **Log:** `data/logs/09_modelo_xgboost_v2.log`

Mismo diseño de validación que la Fase 6 con dos cambios: partición fija de la Fase 7 y **`scale_pos_weight` = 1**
(en la v1 ponderar no mejoró el AUC-PR y sobreestimó las probabilidades).

### Resultados (3.7 min)

- **Datos:** entrenamiento 39,868 (6,005 conglomerados) · prueba 9,969 (1,486 conglomerados) · prevalencia 11.9 %.
- **Hiperparámetros elegidos:** `max_depth` 4 · `n_estimators` 613 · `learning_rate` 0.021 · `min_child_weight` 16.9 ·
  `subsample` 0.67 · `colsample_bytree` 0.80 · `gamma` 3.54 · `reg_lambda` 0.26 · `scale_pos_weight` 1. Umbral (máx. F1 OOF): **0.201**.
- **CV (5 pliegues agrupados):** AUC-ROC 0.794 ± 0.015 · AUC-PR 0.352 ± 0.004 · MCC 0.316 ± 0.016 → la prueba coincide.

### Comparación v1 vs v2 (cada una en su propio conjunto de prueba)

| | v1 · 217,535 · 35 variables | **v2 · 49,837 · 18 variables** |
|---|---|---|
| Productores en prueba | 43,504 | 9,969 |
| AUC-ROC | 0.816 | **0.801** |
| AUC-PR (referencia trivial) | 0.376 (0.112) → 3.4× | **0.371 (0.119) → 3.1×** |
| Balanced accuracy | 0.696 | **0.695** |
| F1 (con crédito) | 0.420 | **0.404** |
| Recall / precisión (con crédito) | 0.506 / 0.359 | **0.548 / 0.320** |
| MCC | 0.339 | **0.313** |
| Brier (referencia trivial) | 0.099 (0.100) | **0.089 (0.105)** |
| Calibración | Sobreestima (decil 0.64 → 42 % real) | **Calibrado (decil 0.43 → 42 % real)** |
| Tiempo de entrenamiento | 51 min | **3.7 min** |

**Conclusión:** con 4.4 veces menos datos y la mitad de variables, la v2 pierde poco poder discriminante
(−0.015 AUC-ROC, −0.026 MCC), mantiene la balanced accuracy y **gana calibración**: sus probabilidades se
pueden interpretar directamente. **La v2 es el modelo final** para SHAP y el dashboard.

- **Por año (prueba):** AUC-ROC 0.756 (2016) a 0.830 (2023).
- **Por región (prueba):** Costa AUC-PR 0.50 (prevalencia 22.8 %) · Sierra 0.28 (8.1 %) · Selva 0.27 (11.3 %).

---

## Fase 10 · Interpretación con SHAP del modelo final — 13/11/2026

**Script:** `src/09_shap_interpretacion.py` · **Log:** `data/logs/10_shap_interpretacion.log` ·
**Resultado:** [`../reports/shap/resumen_shap.md`](../reports/shap/resumen_shap.md) · valores por productor: `data/processed/shap_v2_prueba.parquet`

- **Sobre el conjunto de prueba** (9,969 productores no vistos). SHAP exacto de XGBoost (`pred_contribs`);
  se verificó que la suma de aportes reconstruye cada probabilidad predicha.
- **Efectos en puntos porcentuales** mediante dependencia parcial: se cambia una variable para todos los productores
  (No → Sí, o percentil 25 → 75) y se mide el cambio medio de la probabilidad.
- **Figuras:** importancia global, dirección del efecto (beeswarm), forma del efecto (6 variables numéricas),
  prácticas y servicios, efecto por departamento, y 3 casos individuales (alta probabilidad, baja probabilidad, Puno).
- **Corrección:** en el beeswarm, departamento y región se coloreaban por su código numérico → se muestran en gris (sin orden).

| Factor | Efecto |
|---|---|
| Superficie cosechada 0.29 → 2.5 ha | +6.2 pp (factor más importante) |
| Asociado | +5.6 pp |
| Capacitación | +4.4 pp |
| Usa fertilizantes | +4.2 pp |
| % cultivos con riego 0 → 100 % | +3.2 pp |
| Arrienda tierra / usa plaguicidas | +3.0 pp |
| Tamaño del hogar 2 → 4 | +2.9 pp |
| Edad 44 → 65 años | −2.4 pp (quiebre después de los 60–65) |
| Nivel educativo prim. incompleta → sec. completa | +1.9 pp |

**Hallazgo para Puno:** efecto del departamento positivo (+0.15 log-odds); su bajo acceso (6.6 %) se explica por las
características de sus productores, no por la ubicación. Departamentos con efecto más negativo: Áncash, Loreto, Huánuco.

**Advertencia:** SHAP describe asociaciones en el modelo, no efectos causales.

---

## Fase 11 · Dashboard de resultados y procedimiento — 13/11/2026

**Enlace:** https://claude.ai/artifact/Jca5wtfNZELQpz8twFk44q (privado hasta que se comparta desde el menú Compartir)
· **Código de la página:** [`../dashboard/index.html`](../dashboard/index.html), [`../dashboard/graficos.js`](../dashboard/graficos.js)
· **Datos:** `src/10_exportar_dashboard.py` → `data/dashboard/*.json`

- **Datos que se suben:** solo agregados (tasas, métricas, curvas, SHAP medios, conteos). Ningún registro individual de productor.
  4 archivos JSON (procedimiento, datos, modelo, shap) → 21 fuentes de datos en el tablero, cada una con el código que la generó.
- **5 pestañas:**
  1. **Resumen:** registros procesados (6,288,812), productores del modelo final (49,837), AUC-ROC y AUC-PR, factores principales, acceso por año.
  2. **Procedimiento:** línea de tiempo de los 16 pasos, embudo de registros (escala logarítmica), reglas de limpieza y registro de decisiones.
  3. **Datos:** acceso a crédito por año, por perfil, servicios y mercado, y por departamento.
  4. **Modelo:** métricas v1 vs v2, curvas ROC y precisión–recall, calibración, matriz de confusión, desempeño por año y región, selección de variables.
  5. **Interpretación:** importancia SHAP, efectos en puntos porcentuales, forma del efecto, efecto por departamento e importancia por región.
- Cada número y gráfico enlaza con su fuente; los gráficos tienen descripción para lectores de pantalla y muestran el valor al pasar el cursor.
- **Verificación:** la revisión automática del tablero terminó en *passed*, sin errores de carga ni números que no coincidan con sus datos.
- **Corrección:** con el panel angosto se cortaban las etiquetas de las barras → más espacio para etiquetas en pantallas menores de 560 px.

---

## Fase 12 · Dashboard en Plotly Dash — 13/11/2026

**Código:** [`../app/app.py`](../app/app.py) y [`../app/assets/estilo.css`](../app/assets/estilo.css) · **Datos:** `app/datos/*.json` (los mismos agregados de la Fase 11)
· **Ejecutar:** `python app/app.py` → http://127.0.0.1:8050

- **Motivo:** indicación de migrar el tablero a Plotly Dash, con colores planos (sin degradados), letra grande y estructura directa.
- **Estilo:** fondo blanco, azul para la serie principal y naranja para lo resaltado; texto base de 17 px, gráficos de 15 px como mínimo.
- **5 pestañas,** cada una abre con un mensaje clave: Resumen, Procedimiento, Datos, Modelo e Interpretación.
- **Interactivo:** selector de grupo (Datos), de métrica por año/región (Modelo) y de variable para la forma del efecto (Interpretación).
- **Revisión en el navegador:** se corrigieron etiquetas de barras cortadas, el eje de años amontonado y el formato "18.0 variables".
  Sin errores del servidor.
- **Rediseño (13/11/2026, a pedido del usuario):**
  - El procedimiento se presenta **en limpio**: 9 pasos en lenguaje sencillo con su conteo de registros, sin nombres de carpetas,
    scripts ni pasos descartados; 8 decisiones metodológicas en tarjetas; embudo de 6 etapas.
  - Solo se muestra el modelo final (sin la comparación con la v1) y las variables con su descripción, no con su nombre interno.
  - Tooltips legibles (fondo marino sólido, texto blanco de 16 px); se quitó el pie de página.
  - Más diseño, sin degradados: cabecera en banda marino con chips, pestañas tipo botón, indicadores con franja de color,
    mensaje clave destacado, pasos en tarjetas y eje logarítmico solo con 10k / 100k / 1M / 10M.
- **Diseño moderno tipo "bento" (13/11/2026, a pedido del usuario, con referencias visuales):**
  - Barra lateral verde con el menú de las 5 secciones (sin perfil ni cuenta) y un resumen del modelo al pie.
  - Lienzo gris claro con tarjetas blancas redondeadas en mosaico; paleta verde, coral, menta, rosa y ámbar (colores planos).
  - Indicadores con punto de color, cifra grande con los miles atenuados y etiqueta de comparación.
  - Nuevos gráficos: medidor semicircular del AUC-ROC y dona de productores con y sin crédito; barras con esquinas redondeadas.
  - Se quitó el rótulo "Mensaje clave": cada sección abre con su título y una línea de síntesis debajo.

---

## Fase 13 · Informe en LaTeX — 13/11/2026

**Archivos:** [`../informe/informe_credito_ena.tex`](../informe/informe_credito_ena.tex) · PDF: `informe/informe_credito_ena.pdf` (5 páginas) · figuras en `informe/figuras/`

- **Plantilla del curso sin modificar;** solo se reemplazó "[ACA PON EL TITULO]" por el título.
  La plantilla tiene `\documentclass` dos veces: pdflatex lo reporta como error pero genera el PDF completo.
- **Contenido:** resumen, objetivo, datos y procesamiento, metodología (MCC, descomposición SHAP), resultados (3 tablas y 3 figuras),
  discusión y limitaciones, conclusiones y 6 referencias.

**Guía de interpretación del dashboard** (13/11/2026): [`../informe/guia_interpretacion_dashboard.tex`](../informe/guia_interpretacion_dashboard.tex)
· PDF de 16 páginas. Interpreta cada gráfico y tabla del dashboard, incluidas todas las opciones de los selectores
(14 grupos de acceso a crédito, 5 métricas por año y región, 6 variables de la forma del efecto) y explica por qué
2014, 2015, 2018, 2020 y 2021 no están en el modelo.

---

## Registro de decisiones

| # | Decisión | Alternativas | Motivo |
|---|---|---|---|
| D01 | Usar `.sav` y descartar el CSV de 35 GB | Reparar el CSV | CSV incompleto (26 % de las filas) |
| D02 | DuckDB como base de datos | PostgreSQL, MySQL, SQLite, MongoDB | Límites de columnas/fila; DuckDB es columnar y lee Parquet |
| D03 | Parquet por año | CSV | 283 MB vs 35 GB; tipos y nulos correctos |
| D04 | Una fila por productor-año | Mantener formato apilado | Unidad de análisis del modelo |
| D05 | Excluir llaves sin cuestionario principal | Mantenerlas marcadas | 2021: 40,855 llaves de derivados sin productor |
| D06 | Conteos NULL cuando el capítulo no existe | 0 | No confundir "no preguntado" con "cero" |
| D07 | Sin validación externa INEI | Comparar con publicaciones | Decisión del equipo |
| D08 | Objetivo: solicitó y obtuvo crédito | Solo "solicitó"; "obtuvo si solicitó" | Prevalencia ~11 %, 10 años con dato; "obtuvo si solicitó" ≈ 90 % y n pequeño |
| D09 | Años 2016, 2017, 2019, 2022–2025 | Incluir 2014, 2015, 2018 imputando | Faltan superficie en ha, experiencia y parcelas |
| D10 | Solo pequeños y medianos (`CODIGO = 1`) | Incluir empresas | Ausentes en 2022–2023; otra población |
| D11 | Montos en soles → sí/no | Deflactar | Simplicidad y comparabilidad |
| D12 | Un solo algoritmo: XGBoost | Comparar 4 algoritmos | Indicación del ingeniero |
| D13 | CV agrupada por conglomerado | k-fold aleatorio | Evita optimismo por vecinos en entrenamiento y prueba |
| D14 | Pesos de clase en lugar de SMOTE | SMOTE | Evita fuga y datos sintéticos |
| D15 | Umbral 0.423 (máx. F1 en OOF) | 0.5 | Con 0.5 el recall cae a 0.39; el umbral se elige sin mirar la prueba |
| D16 | Limpieza con 8 reglas + dataset completo sin imputar | Imputar faltantes | Indicación de limpieza profunda; sobran datos para descartar incompletos |
| D17 | Muestra estratificada de ≤ 50,000 por año × región, por conglomerados | Solo 2023–2025; solo 2025 | Indicación de ≤ 50k; mantiene los 7 años y la validación agrupada (elección del usuario) |
| D18 | 18 predictores por SHAP + redundancia + curva | Mantener 35 | Indicación de ~20 variables; no se pierde desempeño (AUC-PR 0.342 vs 0.343) |
| D19 | `scale_pos_weight` = 1 en la v2 | Buscarlo | En la v1 no mejoró el AUC-PR y sobreestimó las probabilidades |
| D20 | La v2 es el modelo final | v1 | Desempeño similar con menos datos y variables, y probabilidades calibradas |
| D21 | SHAP sobre la prueba + efectos en puntos porcentuales | SHAP sobre entrenamiento; solo log-odds | Interpretar con datos no vistos y en una escala comprensible |
| D22 | El dashboard solo recibe resultados agregados | Subir la base de productores | Privacidad: cualquiera con acceso al enlace puede leer los archivos |
| D23 | Dashboard en Plotly Dash con estilo plano y letra grande | Mantener solo el tablero web | Indicación del usuario |
| D24 | Informe de 5 páginas con la plantilla del curso intacta | Informe extenso | Indicación del usuario (máximo 5–6 hojas) |
