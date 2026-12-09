# Análisis exploratorio · acceso a crédito

- Productores en la muestra: **217,535** · con crédito: **24,455** (11.2 % muestra; **9.7 % ponderado**).
- Desbalance: 1 productor con crédito por cada 7.9 sin crédito.
- Conglomerados/segmentos (`GRUPO_CV`): 30,454 · departamentos: 25.

## Por año

![](01_credito_por_anio.png)

|   ANIO |   n_muestra |   con_credito_muestra |   tasa_credito |   productores_expandidos |
|-------:|------------:|----------------------:|---------------:|-------------------------:|
|   2016 |       27463 |                  3732 |           11.7 |              2.19832e+06 |
|   2017 |       27406 |                  3400 |           11.1 |              2.18807e+06 |
|   2019 |       26936 |                  2600 |            9   |              2.16984e+06 |
|   2022 |       29241 |                  2848 |            8.4 |              2.17846e+06 |
|   2023 |       30526 |                  3297 |            9.1 |              2.47565e+06 |
|   2024 |       37514 |                  4237 |            8.7 |              2.36908e+06 |
|   2025 |       38449 |                  4341 |            9.8 |              2.50703e+06 |

## Perfil del productor

![](02_credito_perfil_productor.png)

## Servicios, mercado y tecnología

![](03_credito_servicios_mercado.png)

## Departamentos (ponderado)

- Menor acceso: 16 (2.8 %), 02 (3.8 %), 13 (5.6 %)
- Mayor acceso: 24 (27.8 %), 14 (22.9 %), 04 (18.5 %)

## Poder discriminante individual (AUC univariado)

![](04_poder_univariado.png)

## Pares de predictores muy correlacionados (|Spearman| ≥ 0.5)

| var_1              | var_2                 |   spearman |
|:-------------------|:----------------------|-----------:|
| VENDE_CULTIVOS     | PCT_CULTIVOS_VENDIDOS |      0.851 |
| PAGA_AGUA_RIEGO    | COMISION_REGANTES     |      0.815 |
| TIENE_PECUARIO     | N_ESPECIES_PECUARIAS  |      0.775 |
| PCT_CULTIVOS_RIEGO | PAGA_AGUA_RIEGO       |      0.725 |
| PCT_CULTIVOS_RIEGO | COMISION_REGANTES     |      0.722 |
| EDAD               | EXPERIENCIA           |      0.7   |
| USA_FERTILIZANTES  | USA_PLAGUICIDAS       |      0.666 |
| SUP_TOTAL_HA       | SUP_COSECHADA_HA      |      0.628 |

## Valores faltantes por predictor (%)

|                     |   pct_faltante |
|:--------------------|---------------:|
| PCT_CULTIVOS_RIEGO  |            8.5 |
| ARRIENDA_TIERRA     |            4.3 |
| PAGA_AGUA_RIEGO     |            4.3 |
| PAGA_ASISTENCIA_TEC |            4.3 |
| COMISION_REGANTES   |            2.6 |
| USA_FERTILIZANTES   |            1.8 |
| ANALISIS_SUELO      |            1.8 |
| USA_PLAGUICIDAS     |            1.8 |
| USA_ABONOS          |            1.8 |
| SUP_TOTAL_HA        |            0.6 |
| N_PARCELAS          |            0.6 |
| VIVE_EN_PARCELA     |            0.6 |