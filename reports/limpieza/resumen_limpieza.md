# Limpieza profunda y muestra estratificada

## Reglas de limpieza (en orden)

| codigo   | regla                                                         |   eliminados |   eliminados_con_credito |   quedan |
|:---------|:--------------------------------------------------------------|-------------:|-------------------------:|---------:|
| —        | Dataset de modelado inicial                                   |            0 |                        0 |   217535 |
| L1       | Edad < 18 o > 100 años                                        |           15 |                        0 |   217520 |
| L2       | Experiencia > edad − 10                                       |         1644 |                      145 |   215876 |
| L3       | Superficie total faltante                                     |         1385 |                       89 |   214491 |
| L4       | Superficie total > 500 ha                                     |          273 |                       34 |   214218 |
| L5       | Superficie cosechada > 3 × superficie total                   |          140 |                       35 |   214078 |
| L6       | Sin cultivos cosechados ni animales                           |         9685 |                      446 |   204393 |
| L7       | 3 o más predictores faltantes                                 |         2980 |                      252 |   201413 |
| T1       | % cultivos con riego = 0 si no tiene cultivos (4,297 valores) |            0 |                        0 |   201413 |
| L8       | Cualquier faltante restante (dataset completo)                |         4847 |                      341 |   196566 |

**Dataset limpio:** 196,566 productores (20,969 eliminados, 9.6 %) · sin faltantes en los 35 predictores.

## Muestra estratificada

- Estratos año × región: 21 · conglomerados muestreados: 7,491
- **Muestra: 49,837 productores** · con crédito: 5,937 (11.9 %)
- Entrenamiento: 39,868 · prueba: 9,969 (conglomerados sin solapamiento)

|   ANIO |   limpio |   muestra |   % con crédito muestra |
|-------:|---------:|----------:|------------------------:|
|   2016 |    25324 |      6362 |                    15.2 |
|   2017 |    24973 |      6235 |                    12.8 |
|   2019 |    24871 |      6408 |                    10.2 |
|   2022 |    26784 |      6788 |                     9.8 |
|   2023 |    26750 |      6795 |                    11.6 |
|   2024 |    33690 |      8568 |                    12.3 |
|   2025 |    34174 |      8681 |                    11.8 |

## ¿La muestra representa a la población limpia?

|                           |   Población limpia |   Muestra 50k |     entrenamiento |     prueba |
|:--------------------------|-------------------:|--------------:|------------------:|-----------:|
| n                         |          196566    |      49837    |          39868    |    9969    |
| % con crédito (muestra)   |              11.76 |         11.91 |             11.91 |      11.91 |
| % con crédito (ponderado) |              10.1  |         10.13 |             10.19 |       9.88 |
| % Costa                   |              20.96 |         20.87 |             20.81 |      21.11 |
| % Sierra                  |              58.37 |         58.48 |             58.72 |      57.5  |
| % Selva                   |              20.66 |         20.65 |             20.47 |      21.4  |
| media EDAD                |              54.96 |         54.92 |             55.01 |      54.59 |
| media EDUCACION           |               4.5  |          4.51 |              4.52 |       4.47 |
| media SUP_TOTAL_HA        |               9.05 |          8.76 |              8.89 |       8.22 |
| media TAM_HOGAR           |               3.1  |          3.1  |              3.1  |       3.12 |
| % SEXO_MUJER              |              26.65 |         26.5  |             26.56 |      26.23 |
| % ASOCIADO                |               7.34 |          7.18 |              7.25 |       6.92 |
| % ASISTENCIA_TECNICA      |               5.7  |          5.47 |              5.57 |       5.1  |
| % VENDE_CULTIVOS          |              70.16 |         70.32 |             70.3  |      70.41 |