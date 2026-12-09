# Resultados · XGBoost para acceso a crédito

- Entrenamiento: **39,868** productores (6,005 conglomerados) · prueba: **9,969** (1,486 conglomerados, sin solapamiento).
- Datos: `data/processed/modelo_credito_50k.parquet` · predictores: SUP_COSECHADA_HA, DEPARTAMENTO, EDAD, TAM_HOGAR, USA_FERTILIZANTES, EDUCACION, USA_PLAGUICIDAS, SUP_TOTAL_HA, PCT_CULTIVOS_RIEGO, PCT_CULTIVOS_VENDIDOS, REGION, VENDE_LIMA_REGIONAL, ASOCIADO, ARRIENDA_TIERRA, CAPACITACION, N_PARCELAS, N_ESPECIES_PECUARIAS, USA_INFO_PRECIOS
- 18 predictores · búsqueda aleatoria de 40 combinaciones × 5 pliegues agrupados y estratificados · 4 min.
- Umbral de decisión (máximo F1 en predicciones fuera de muestra): **0.201**.

## Métricas en la prueba

|                         |   XGBoost (umbral 0.201) |   XGBoost (umbral 0.5) |   XGBoost ponderado FACTOR_EXP (umbral 0.201) |   Referencia trivial (prevalencia) |
|:------------------------|-------------------------:|-----------------------:|----------------------------------------------:|-----------------------------------:|
| AUC-ROC                 |                    0.801 |                  0.801 |                                         0.8   |                              0.5   |
| AUC-PR                  |                    0.371 |                  0.371 |                                         0.335 |                              0.119 |
| Balanced accuracy       |                    0.695 |                  0.547 |                                         0.679 |                              0.5   |
| F1 (con crédito)        |                    0.404 |                  0.179 |                                         0.375 |                              0     |
| Precisión (con crédito) |                    0.32  |                  0.525 |                                         0.311 |                              0     |
| Recall / sensibilidad   |                    0.548 |                  0.108 |                                         0.474 |                              0     |
| Especificidad           |                    0.842 |                  0.987 |                                         0.885 |                              1     |
| MCC                     |                    0.313 |                  0.198 |                                         0.299 |                              0     |
| Kappa de Cohen          |                    0.298 |                  0.144 |                                         0.291 |                              0     |
| Accuracy                |                    0.807 |                  0.882 |                                         0.844 |                              0.881 |
| Brier                   |                    0.089 |                  0.089 |                                         0.077 |                              0.105 |
| Log-loss                |                    0.298 |                  0.298 |                                         0.266 |                              0.365 |

![](01_curvas_roc_pr.png)

## Estabilidad en validación cruzada (5 pliegues agrupados, entrenamiento)

|                         |   media |   desv. est. |
|:------------------------|--------:|-------------:|
| AUC-ROC                 |   0.794 |        0.015 |
| AUC-PR                  |   0.352 |        0.004 |
| Balanced accuracy       |   0.691 |        0.013 |
| F1 (con crédito)        |   0.406 |        0.013 |
| Precisión (con crédito) |   0.33  |        0.007 |
| Recall / sensibilidad   |   0.528 |        0.032 |
| Especificidad           |   0.855 |        0.008 |
| MCC                     |   0.316 |        0.016 |
| Kappa de Cohen          |   0.304 |        0.013 |
| Accuracy                |   0.816 |        0.004 |
| Brier                   |   0.09  |        0.001 |
| Log-loss                |   0.303 |        0.006 |

## Ponderar la clase minoritaria (mejor resultado CV por `scale_pos_weight`)

|   param_scale_pos_weight |   mean_test_AUC-PR |   mean_test_AUC-ROC |   mean_test_Balanced accuracy |
|-------------------------:|-------------------:|--------------------:|------------------------------:|
|                        1 |             0.3521 |              0.7946 |                        0.5578 |

## Desempeño por año y región (prueba)

| grupo   | valor   |    n |   prevalencia |   AUC-ROC |   AUC-PR |   Balanced accuracy |   F1 (con crédito) |   MCC |
|:--------|:--------|-----:|--------------:|----------:|---------:|--------------------:|-------------------:|------:|
| ANIO    | 2016    | 1348 |         0.171 |     0.756 |    0.433 |               0.666 |              0.433 | 0.302 |
| ANIO    | 2017    | 1267 |         0.128 |     0.814 |    0.4   |               0.713 |              0.438 | 0.347 |
| ANIO    | 2019    | 1234 |         0.115 |     0.797 |    0.338 |               0.643 |              0.337 | 0.236 |
| ANIO    | 2022    | 1361 |         0.087 |     0.816 |    0.329 |               0.72  |              0.383 | 0.327 |
| ANIO    | 2023    | 1323 |         0.113 |     0.83  |    0.404 |               0.71  |              0.415 | 0.334 |
| ANIO    | 2024    | 1673 |         0.118 |     0.804 |    0.369 |               0.712 |              0.418 | 0.333 |
| ANIO    | 2025    | 1763 |         0.107 |     0.806 |    0.361 |               0.706 |              0.385 | 0.307 |
| REGION  | Costa   | 2104 |         0.228 |     0.769 |    0.496 |               0.692 |              0.5   | 0.322 |
| REGION  | Sierra  | 5732 |         0.081 |     0.795 |    0.276 |               0.638 |              0.318 | 0.253 |
| REGION  | Selva   | 2133 |         0.113 |     0.759 |    0.269 |               0.645 |              0.325 | 0.223 |

## Calibración y matriz de confusión

![](02_calibracion.png) ![](03_matriz_confusion.png)

## Hiperparámetros elegidos

```json
{
  "colsample_bytree": 0.8005575058716043,
  "gamma": 3.540362888980227,
  "learning_rate": 0.02097077545038924,
  "max_depth": 4,
  "min_child_weight": 16.852108912838144,
  "n_estimators": 613,
  "reg_alpha": 0.00610149136730271,
  "reg_lambda": 0.2620503255096255,
  "scale_pos_weight": 1.0,
  "subsample": 0.6733618039413735
}
```