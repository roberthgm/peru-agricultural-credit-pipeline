# Resultados · XGBoost para acceso a crédito

- Entrenamiento: **174,031** productores (24,347 conglomerados) · prueba: **43,504** (6,107 conglomerados, sin solapamiento).
- 35 predictores · búsqueda aleatoria de 40 combinaciones × 5 pliegues agrupados y estratificados · 51 min.
- Umbral de decisión (máximo F1 en predicciones fuera de muestra): **0.423**.

## Métricas en la prueba

|                         |   XGBoost (umbral 0.423) |   XGBoost (umbral 0.5) |   XGBoost ponderado FACTOR_EXP (umbral 0.423) |   Referencia trivial (prevalencia) |
|:------------------------|-------------------------:|-----------------------:|----------------------------------------------:|-----------------------------------:|
| AUC-ROC                 |                    0.816 |                  0.816 |                                         0.823 |                              0.5   |
| AUC-PR                  |                    0.376 |                  0.376 |                                         0.346 |                              0.112 |
| Balanced accuracy       |                    0.696 |                  0.661 |                                         0.678 |                              0.5   |
| F1 (con crédito)        |                    0.42  |                  0.403 |                                         0.392 |                              0     |
| Precisión (con crédito) |                    0.359 |                  0.414 |                                         0.352 |                              0     |
| Recall / sensibilidad   |                    0.506 |                  0.392 |                                         0.441 |                              0     |
| Especificidad           |                    0.886 |                  0.93  |                                         0.915 |                              1     |
| MCC                     |                    0.339 |                  0.33  |                                         0.322 |                              0     |
| Kappa de Cohen          |                    0.332 |                  0.329 |                                         0.32  |                              0     |
| Accuracy                |                    0.843 |                  0.869 |                                         0.87  |                              0.888 |
| Brier                   |                    0.099 |                  0.099 |                                         0.086 |                              0.1   |
| Log-loss                |                    0.325 |                  0.325 |                                         0.292 |                              0.352 |

![](01_curvas_roc_pr.png)

## Estabilidad en validación cruzada (5 pliegues agrupados, entrenamiento)

|                         |   media |   desv. est. |
|:------------------------|--------:|-------------:|
| AUC-ROC                 |   0.811 |        0.004 |
| AUC-PR                  |   0.362 |        0.007 |
| Balanced accuracy       |   0.692 |        0.006 |
| F1 (con crédito)        |   0.411 |        0.008 |
| Precisión (con crédito) |   0.346 |        0.009 |
| Recall / sensibilidad   |   0.506 |        0.013 |
| Especificidad           |   0.879 |        0.005 |
| MCC                     |   0.328 |        0.01  |
| Kappa de Cohen          |   0.32  |        0.01  |
| Accuracy                |   0.837 |        0.004 |
| Brier                   |   0.102 |        0.001 |
| Log-loss                |   0.331 |        0.002 |

## Ponderar la clase minoritaria (mejor resultado CV por `scale_pos_weight`)

|   param_scale_pos_weight |   mean_test_AUC-PR |   mean_test_AUC-ROC |   mean_test_Balanced accuracy |
|-------------------------:|-------------------:|--------------------:|------------------------------:|
|                  1       |             0.3614 |              0.8118 |                        0.5623 |
|                  2.80981 |             0.3617 |              0.8114 |                        0.6628 |
|                  7.89502 |             0.3599 |              0.8103 |                        0.7311 |

## Desempeño por año y región (prueba)

| grupo   | valor   |     n |   prevalencia |   AUC-ROC |   AUC-PR |   Balanced accuracy |   F1 (con crédito) |   MCC |
|:--------|:--------|------:|--------------:|----------:|---------:|--------------------:|-------------------:|------:|
| ANIO    | 2016    |  5324 |         0.14  |     0.798 |    0.393 |               0.678 |              0.43  | 0.328 |
| ANIO    | 2017    |  5431 |         0.125 |     0.816 |    0.414 |               0.702 |              0.45  | 0.364 |
| ANIO    | 2019    |  5812 |         0.094 |     0.796 |    0.302 |               0.653 |              0.341 | 0.265 |
| ANIO    | 2022    |  5728 |         0.098 |     0.81  |    0.346 |               0.684 |              0.386 | 0.312 |
| ANIO    | 2023    |  6243 |         0.099 |     0.832 |    0.395 |               0.709 |              0.418 | 0.349 |
| ANIO    | 2024    |  7489 |         0.119 |     0.823 |    0.405 |               0.712 |              0.448 | 0.366 |
| ANIO    | 2025    |  7477 |         0.114 |     0.826 |    0.375 |               0.712 |              0.435 | 0.355 |
| REGION  | Costa   |  9320 |         0.2   |     0.787 |    0.477 |               0.715 |              0.502 | 0.357 |
| REGION  | Sierra  | 25286 |         0.076 |     0.813 |    0.292 |               0.645 |              0.343 | 0.289 |
| REGION  | Selva   |  8898 |         0.125 |     0.773 |    0.314 |               0.651 |              0.368 | 0.266 |

## Calibración y matriz de confusión

![](02_calibracion.png) ![](03_matriz_confusion.png)

## Hiperparámetros elegidos

```json
{
  "colsample_bytree": 0.9492770942635396,
  "gamma": 3.0321452982979498,
  "learning_rate": 0.020428056355220967,
  "max_depth": 8,
  "min_child_weight": 39.56020366777373,
  "n_estimators": 352,
  "reg_alpha": 0.0010440532432825318,
  "reg_lambda": 0.23443591747064807,
  "scale_pos_weight": 2.8098072195963337,
  "subsample": 0.7942455014344907
}
```