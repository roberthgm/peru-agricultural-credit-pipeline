# Selección de variables

- Solo entrenamiento: 39,868 productores, 6,005 conglomerados. La prueba no se usa.
- XGBoost {'n_estimators': 500, 'learning_rate': 0.03, 'max_depth': 6, 'min_child_weight': 10, 'subsample': 0.8, 'colsample_bytree': 0.8, 'reg_lambda': 1.0, 'scale_pos_weight': 1.0} · CV 5 pliegues agrupada y estratificada.
- **Seleccionadas: 18 de 35.** AUC-PR CV con 18: 0.3415 vs 35 variables: 0.3431 (diferencia -0.0016).

## Pares redundantes (|Spearman| ≥ 0.70)

| var_1              | var_2                 |   spearman | se_elimina        | se_conserva           |
|:-------------------|:----------------------|-----------:|:------------------|:----------------------|
| EDAD               | EXPERIENCIA           |      0.719 | EXPERIENCIA       | EDAD                  |
| PCT_CULTIVOS_RIEGO | PAGA_AGUA_RIEGO       |      0.714 | PAGA_AGUA_RIEGO   | PCT_CULTIVOS_RIEGO    |
| PCT_CULTIVOS_RIEGO | COMISION_REGANTES     |      0.71  | COMISION_REGANTES | PCT_CULTIVOS_RIEGO    |
| PAGA_AGUA_RIEGO    | COMISION_REGANTES     |      0.817 | COMISION_REGANTES | PAGA_AGUA_RIEGO       |
| VENDE_CULTIVOS     | PCT_CULTIVOS_VENDIDOS |      0.812 | VENDE_CULTIVOS    | PCT_CULTIVOS_VENDIDOS |
| TIENE_PECUARIO     | N_ESPECIES_PECUARIAS  |      0.735 | TIENE_PECUARIO    | N_ESPECIES_PECUARIAS  |

## Curva de desempeño

![](02_curva_numero_variables.png)

|   k |   auc_pr_cv |   auc_pr_sd |   auc_roc_cv | nota                        |
|----:|------------:|------------:|-------------:|:----------------------------|
|   5 |      0.3035 |      0.0057 |       0.7623 | nan                         |
|   8 |      0.3151 |      0.0106 |       0.7718 | nan                         |
|  10 |      0.3215 |      0.0104 |       0.7762 | nan                         |
|  12 |      0.3239 |      0.0126 |       0.7781 | nan                         |
|  15 |      0.3395 |      0.0087 |       0.7873 | nan                         |
|  18 |      0.3415 |      0.0078 |       0.7888 | nan                         |
|  19 |      0.3391 |      0.0061 |       0.788  | nan                         |
|  20 |      0.3401 |      0.0048 |       0.789  | nan                         |
|  21 |      0.3393 |      0.0083 |       0.7903 | nan                         |
|  25 |      0.3406 |      0.008  |       0.7911 | nan                         |
|  30 |      0.3394 |      0.0068 |       0.7906 | nan                         |
|  35 |      0.3431 |      0.0079 |       0.7909 | todas (incluye redundantes) |

## Ranking de los 35 predictores

![](01_importancia_shap_35.png)

|   puesto_shap | variable               |   shap_medio_abs |   seleccionada | motivo                                               |
|--------------:|:-----------------------|-----------------:|---------------:|:-----------------------------------------------------|
|             1 | SUP_COSECHADA_HA       |          0.46132 |              1 | seleccionada                                         |
|             2 | DEPARTAMENTO           |          0.36738 |              1 | seleccionada                                         |
|             3 | EDAD                   |          0.30211 |              1 | seleccionada                                         |
|             4 | TAM_HOGAR              |          0.21474 |              1 | seleccionada                                         |
|             5 | USA_FERTILIZANTES      |          0.19733 |              1 | seleccionada                                         |
|             6 | EDUCACION              |          0.15531 |              1 | seleccionada                                         |
|             7 | USA_PLAGUICIDAS        |          0.13855 |              1 | seleccionada                                         |
|             8 | SUP_TOTAL_HA           |          0.12184 |              1 | seleccionada                                         |
|             9 | PCT_CULTIVOS_RIEGO     |          0.10408 |              1 | seleccionada                                         |
|            10 | PCT_CULTIVOS_VENDIDOS  |          0.0983  |              1 | seleccionada                                         |
|            11 | REGION                 |          0.09797 |              1 | seleccionada                                         |
|            12 | VENDE_LIMA_REGIONAL    |          0.0978  |              1 | seleccionada                                         |
|            13 | ASOCIADO               |          0.08185 |              1 | seleccionada                                         |
|            14 | EXPERIENCIA            |          0.0816  |              0 | redundante con EDAD (Spearman 0.72)                  |
|            15 | ARRIENDA_TIERRA        |          0.07735 |              1 | seleccionada                                         |
|            16 | CAPACITACION           |          0.07605 |              1 | seleccionada                                         |
|            17 | N_PARCELAS             |          0.06776 |              1 | seleccionada                                         |
|            18 | N_ESPECIES_PECUARIAS   |          0.05718 |              1 | seleccionada                                         |
|            19 | USA_INFO_PRECIOS       |          0.05058 |              1 | seleccionada                                         |
|            20 | PAGA_AGUA_RIEGO        |          0.0489  |              0 | redundante con PCT_CULTIVOS_RIEGO (Spearman 0.71)    |
|            21 | N_CULTIVOS             |          0.04799 |              0 | fuera del top 18 (puesto 19 tras quitar redundantes) |
|            22 | LENGUA_NATIVA          |          0.04797 |              0 | fuera del top 18 (puesto 20 tras quitar redundantes) |
|            23 | ASISTENCIA_TECNICA     |          0.04411 |              0 | fuera del top 18 (puesto 21 tras quitar redundantes) |
|            24 | USA_ABONOS             |          0.0425  |              0 | fuera del top 18 (puesto 22 tras quitar redundantes) |
|            25 | COMISION_REGANTES      |          0.03673 |              0 | redundante con PCT_CULTIVOS_RIEGO (Spearman 0.71)    |
|            26 | SEXO_MUJER             |          0.01822 |              0 | fuera del top 18 (puesto 23 tras quitar redundantes) |
|            27 | VIVE_EN_PARCELA        |          0.01723 |              0 | fuera del top 18 (puesto 24 tras quitar redundantes) |
|            28 | VENDE_AGROIND_EXTERIOR |          0.01541 |              0 | fuera del top 18 (puesto 25 tras quitar redundantes) |
|            29 | ANALISIS_SUELO         |          0.01096 |              0 | fuera del top 18 (puesto 26 tras quitar redundantes) |
|            30 | TIENE_PECUARIO         |          0.01034 |              0 | redundante con N_ESPECIES_PECUARIAS (Spearman 0.73)  |
|            31 | RIEGO_TECNIFICADO      |          0.00872 |              0 | fuera del top 18 (puesto 27 tras quitar redundantes) |
|            32 | VENDE_CULTIVOS         |          0.0055  |              0 | redundante con PCT_CULTIVOS_VENDIDOS (Spearman 0.81) |
|            33 | MINERIA_CERCA          |          0.00542 |              0 | fuera del top 18 (puesto 28 tras quitar redundantes) |
|            34 | CERTIFICACION          |          0.00252 |              0 | fuera del top 18 (puesto 29 tras quitar redundantes) |
|            35 | PAGA_ASISTENCIA_TEC    |          0.00219 |              0 | fuera del top 18 (puesto 30 tras quitar redundantes) |