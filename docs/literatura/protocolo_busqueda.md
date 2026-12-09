# Protocolo de búsqueda bibliográfica · Fase 4

**Pregunta guía:** ¿Qué algoritmos de clasificación y qué esquemas de validación se han usado para
predecir el **acceso a crédito** de productores agropecuarios / hogares rurales a partir de encuestas?

**Qué extraer de cada artículo:** algoritmos, esquema de validación (holdout, k-fold, agrupada,
temporal, espacial), tratamiento del desbalance de clases, métricas, variables más importantes,
interpretabilidad (SHAP, importancia), datos (país, encuesta, n).

---

## 1. Bloques de conceptos

| Bloque | Concepto | Términos (Scopus) |
|---|---|---|
| **B1** | Resultado: acceso a crédito | `"credit access" OR "access to credit" OR "credit constrain*" OR "credit rationing" OR "access to finance" OR "financial inclusion" OR "formal credit" OR "loan access" OR "credit participation" OR "credit uptake" OR microcredit OR microfinanc*` |
| **B2** | Población: agro / rural | `farm* OR agricultur* OR smallholder* OR rural OR peasant* OR agrarian OR agribusiness*` |
| **B3** | Método: clasificación con ML | `"machine learning" OR "random forest*" OR xgboost OR "extreme gradient boosting" OR "gradient boost*" OR lightgbm OR catboost OR "decision tree*" OR "support vector machine*" OR "neural network*" OR "ensemble learning" OR "supervised learning" OR "classification model*"` |
| **B4** | Datos: encuestas | `survey* OR "household survey*" OR census OR microdata OR "cross-sectional data"` |
| **B5** | Validación y desbalance | `"cross-validation" OR "cross validation" OR "k-fold" OR "imbalanced" OR "class imbalance" OR smote OR shap OR "feature importance"` |
| **B6** | Región | `peru OR "latin america*" OR andean OR bolivia OR ecuador OR colombia OR mexico OR guatemala OR brazil` |

---

## 2. Ecuaciones de búsqueda (Scopus)

Pegar en **Advanced document search**. Cada ecuación tiene un propósito distinto.

### E1 · Principal (núcleo de la revisión)
Crédito + agro + ML.

```
TITLE-ABS-KEY ( ( "credit access" OR "access to credit" OR "credit constrain*" OR "credit rationing"
  OR "access to finance" OR "financial inclusion" OR "formal credit" OR "loan access"
  OR "credit participation" OR "credit uptake" OR microcredit OR microfinanc* )
AND ( farm* OR agricultur* OR smallholder* OR rural OR peasant* OR agrarian OR agribusiness* )
AND ( "machine learning" OR "random forest*" OR xgboost OR "extreme gradient boosting"
  OR "gradient boost*" OR lightgbm OR catboost OR "decision tree*" OR "support vector machine*"
  OR "neural network*" OR "ensemble learning" OR "supervised learning" OR "classification model*" ) )
AND PUBYEAR > 2014
AND ( LIMIT-TO ( DOCTYPE , "ar" ) OR LIMIT-TO ( DOCTYPE , "cp" ) )
```

### E2 · Ampliada en métodos (inclusión financiera con ML y encuestas, sin restringir a agro)
Para aprender esquemas de validación y manejo de desbalance en problemas parecidos.

```
TITLE-ABS-KEY ( ( "financial inclusion" OR "access to credit" OR "credit access" OR "access to finance"
  OR "credit constrain*" OR "loan access" )
AND ( "machine learning" OR "random forest*" OR xgboost OR "gradient boost*" OR lightgbm OR catboost )
AND ( survey* OR "household survey*" OR census OR microdata ) )
AND PUBYEAR > 2014
AND ( LIMIT-TO ( DOCTYPE , "ar" ) OR LIMIT-TO ( DOCTYPE , "cp" ) )
```

### E3 · Contexto regional (determinantes en Perú y Latinoamérica, con o sin ML)
Para comparar las variables importantes con estudios econométricos de la región (probit/logit).

```
TITLE-ABS-KEY ( ( "credit access" OR "access to credit" OR "credit constrain*" OR "credit rationing"
  OR "financial inclusion" OR "formal credit" OR microcredit )
AND ( farm* OR agricultur* OR smallholder* OR rural OR peasant* )
AND ( peru OR "latin america*" OR andean OR bolivia OR ecuador OR colombia OR mexico OR guatemala ) )
AND PUBYEAR > 2009
```

### E4 · Metodológica (ML con encuestas agrícolas: validación, desbalance, interpretabilidad)
Para justificar validación agrupada / temporal, SMOTE vs. pesos y SHAP en datos de encuestas agro.

```
TITLE-ABS-KEY ( ( farm* OR agricultur* OR smallholder* OR rural )
AND ( "random forest*" OR xgboost OR "gradient boost*" OR lightgbm OR catboost )
AND ( survey* OR "household survey*" OR census )
AND ( "cross-validation" OR "cross validation" OR "k-fold" OR imbalanced OR "class imbalance"
  OR smote OR shap ) )
AND PUBYEAR > 2017
AND ( LIMIT-TO ( DOCTYPE , "ar" ) )
```

### E5 · En español (SciELO, Redalyc, Google Scholar)

```
("acceso al crédito" OR "acceso a crédito" OR "inclusión financiera" OR "crédito agrícola" OR "crédito agropecuario")
AND (agropecuari* OR agrícola OR rural OR productores)
AND ("aprendizaje automático" OR "machine learning" OR "random forest" OR "bosques aleatorios" OR xgboost OR "árboles de decisión")
```
En Google Scholar (sin comodines):
`"acceso al crédito" productores agropecuarios "random forest" OR xgboost OR "aprendizaje automático"`

> **Sintaxis Scopus:** `*` = cualquier terminación (`farm*` → farm, farmer, farming); `" "` = frase;
> `TITLE-ABS-KEY` busca en título, resumen y palabras clave. Si E1 devuelve muy pocos resultados (< 30),
> quitar el último filtro `LIMIT-TO`; si devuelve demasiados (> 400), cambiar `TITLE-ABS-KEY` por `TITLE-ABS`
> en el bloque B3.

---

## 3. Criterios de selección

**Inclusión**
1. La variable a predecir es acceso, uso, restricción o participación en **crédito / servicios financieros**
   a nivel de productor, hogar, finca o persona.
2. Usa al menos **un algoritmo de clasificación** de aprendizaje automático (puede compararlo con logit/probit).
3. Reporta **cómo validó** el modelo y **al menos una métrica** (AUC, accuracy, F1, etc.).
4. Artículo de revista revisada por pares o conferencia indexada; 2015–2026; inglés o español.

**Exclusión**
1. **Credit scoring / riesgo de impago** (predecir si un cliente del banco paga o no): es otro problema
   (los datos son de clientes que *ya* tienen crédito). Solo se guardan como referencia de métodos si son de crédito agrícola.
2. Estudios a nivel macro (país, región, banco) o series de tiempo.
3. Solo econometría sin ML → **solo entran por E3** (contexto de variables), no a la tabla de métodos.
4. Sin acceso al texto completo o sin descripción de la validación.

---

## 4. Flujo de cribado (tipo PRISMA)

```
Identificación   E1 + E2 + E3 + E4 (Scopus) + E5 (español)      → n registros
Duplicados       eliminar por DOI / título                       → n únicos
Cribado          título + resumen con criterios de inclusión     → n candidatos
Elegibilidad     texto completo                                  → n elegibles
Incluidos        tabla de métodos: 10–15 · contexto regional: 5–8
```

Registrar el número en cada paso: sirve para la sección de metodología del informe.

---

## 5. Exportación desde Scopus

1. Ejecutar cada ecuación → **Export** → **CSV**.
2. Marcar: *Citation information*, *Bibliographical information*, *Abstract & keywords*
   (incluye DOI, autores, año, revista, resumen, palabras clave, nº de citas).
3. Guardar en `docs/literatura/busquedas/` con el nombre de la ecuación:
   `scopus_E1.csv`, `scopus_E2.csv`, `scopus_E3.csv`, `scopus_E4.csv`.
4. Anotar en el registro de abajo la fecha y el número de resultados.

## 6. Registro de búsquedas

| Ecuación | Base | Fecha | Resultados | Exportados | Notas |
|---|---|---|---|---|---|
| E1 | Scopus | | | | |
| E2 | Scopus | | | | |
| E3 | Scopus | | | | |
| E4 | Scopus | | | | |
| E5 | SciELO / Scholar | | | | |
| — | OpenAlex / Semantic Scholar | | | | búsqueda complementaria |

## 7. Tabla de extracción (por artículo)

| Campo | Ejemplo |
|---|---|
| Referencia (APA) | Autor, A. (2023). Título. *Revista*, 12(3), 1–20. https://doi.org/… |
| País / datos | Etiopía · encuesta de hogares rurales · n = 3,500 |
| Variable objetivo | Restricción de crédito (sí/no) |
| Algoritmos | Logit, RF, XGBoost, SVM |
| Partición / validación | 70/30 estratificado + 10-fold CV |
| Desbalance | SMOTE en entrenamiento |
| Ajuste de hiperparámetros | Grid search con CV |
| Métricas | AUC, accuracy, F1, recall |
| Mejor modelo y resultado | XGBoost, AUC = 0.84 |
| Interpretabilidad | SHAP |
| Variables más importantes | Tamaño de finca, educación, extensión, asociatividad |
| Limitaciones / notas | Sin validación agrupada; datos de un solo año |
