# Interpretación SHAP · modelo final XGBoost v2

- Conjunto de prueba: 9,969 productores · 18 predictores · probabilidad media predicha 12.3 % (observada 11.9 %).
- SHAP exacto de XGBoost (TreeSHAP); se verificó que reconstruye cada predicción.

## Hallazgos principales (en lenguaje sencillo)

> SHAP muestra **asociaciones dentro del modelo**, no causalidad. Algunas pueden ir en ambos sentidos
> (por ejemplo, el crédito puede financiar fertilizantes o el arriendo de tierra).

1. **La escala de producción es el factor más importante.** Con menos de 1 ha cosechada la probabilidad de
   crédito cae claramente; desde 1 ha sube de forma sostenida hasta más de 10 ha. Pasar de 0.29 a 2.5 ha
   cosechadas (percentil 25 → 75) eleva la probabilidad en **+6.2 puntos porcentuales**.
2. **El lugar importa, aun a igualdad de características.** Áncash, Loreto, Huánuco y La Libertad tienen menor
   acceso que lo esperado; Apurímac, Madre de Dios, Arequipa y Tumbes, mayor.
   **Puno tiene efecto positivo (+0.15):** su bajo acceso observado (6.6 %) se explica por las características de
   sus productores (poca superficie cosechada, edad, hogares pequeños), no por estar en Puno.
3. **La edad marca un quiebre a partir de los 60–65 años.** Hasta los 60 el efecto es estable y positivo; después
   cae fuerte (44 → 65 años: **−2.4 pp**). Hipótesis: límites de edad de las entidades financieras.
4. **Los hogares de una sola persona tienen mucho menos acceso.** Desde 3 miembros el efecto es positivo y estable
   (2 → 4 miembros: **+2.9 pp**).
5. **La educación aumenta el acceso** de forma escalonada hasta secundaria completa; "sin nivel" es el grupo más
   desfavorecido (primaria incompleta → secundaria completa: **+1.9 pp**).
6. **Capital social y servicios:** pertenecer a una asociación (**+5.6 pp**), recibir capacitación (**+4.4 pp**),
   usar fertilizantes (**+4.2 pp**) o plaguicidas (**+3.0 pp**) y arrendar tierra (**+3.0 pp**) se asocian con más crédito.
7. **Riego y orientación al mercado:** tener todos los cultivos con riego (**+3.2 pp**) y vender todo lo producido
   (**+2.2 pp**) frente a ninguno; vender a mercados regionales o de Lima, **+1.9 pp**.
8. **Por región, los 5 factores principales son los mismos** (superficie cosechada, departamento, edad, hogar,
   fertilizantes). Diferencias: la educación pesa más en la Sierra (puesto 6 vs 10 en la Costa) y la asociatividad
   en la Selva (puesto 9 vs 15 en la Costa).

## Importancia global

![](01_importancia_global.png)

|                                  |   |SHAP| medio |
|:---------------------------------|---------------:|
| Superficie cosechada (ha)        |         0.4326 |
| Departamento                     |         0.3348 |
| Edad                             |         0.2738 |
| Tamaño del hogar                 |         0.2241 |
| Usa fertilizantes                |         0.1874 |
| Nivel educativo                  |         0.1433 |
| % cultivos con riego             |         0.1392 |
| Usa plaguicidas                  |         0.1346 |
| % cultivos vendidos              |         0.0957 |
| Vende a mercados regionales/Lima |         0.0957 |
| Recibió capacitación             |         0.0932 |
| Región natural                   |         0.0906 |
| Asociado                         |         0.0877 |
| Superficie total (ha)            |         0.0823 |
| Arrienda tierra                  |         0.0798 |
| Nº de parcelas                   |         0.0496 |
| Nº de especies pecuarias         |         0.0464 |
| Usa información de precios       |         0.0422 |

## Dirección del efecto

![](02_beeswarm.png)

## Forma del efecto (variables numéricas)

![](03_dependencia.png)

Efecto de pasar del percentil 25 al 75 (puntos porcentuales de probabilidad, promedio):

|                                        |    pp |
|:---------------------------------------|------:|
| Superficie cosechada (ha) (0.29 → 2.5) |  6.25 |
| Edad (44 → 65)                         | -2.35 |
| Tamaño del hogar (2 → 4)               |  2.86 |
| Nivel educativo (3 → 6)                |  1.89 |
| % cultivos con riego (0 → 1)           |  3.21 |
| % cultivos vendidos (0 → 1)            |  2.17 |

## Prácticas y servicios (dependencia parcial)

![](04_efecto_binarias.png)

|                                  |   pp |
|:---------------------------------|-----:|
| Asociado                         | 5.58 |
| Recibió capacitación             | 4.37 |
| Usa fertilizantes                | 4.24 |
| Usa plaguicidas                  | 3.01 |
| Arrienda tierra                  | 2.95 |
| Vende a mercados regionales/Lima | 1.87 |
| Usa información de precios       | 0.7  |

## Departamento

![](05_efecto_departamento.png)

## Importancia por región (|SHAP| medio y puesto)

|                                  | Costa       | Selva       | Sierra      |
|:---------------------------------|:------------|:------------|:------------|
| Superficie cosechada (ha)        | 0.455 (#1)  | 0.412 (#1)  | 0.432 (#1)  |
| Departamento                     | 0.296 (#2)  | 0.305 (#2)  | 0.36 (#2)   |
| Edad                             | 0.243 (#3)  | 0.216 (#4)  | 0.307 (#3)  |
| Tamaño del hogar                 | 0.241 (#4)  | 0.2 (#5)    | 0.227 (#4)  |
| Usa fertilizantes                | 0.169 (#5)  | 0.221 (#3)  | 0.182 (#5)  |
| Nivel educativo                  | 0.101 (#10) | 0.135 (#8)  | 0.162 (#6)  |
| % cultivos con riego             | 0.156 (#6)  | 0.163 (#6)  | 0.124 (#8)  |
| Usa plaguicidas                  | 0.124 (#8)  | 0.158 (#7)  | 0.13 (#7)   |
| % cultivos vendidos              | 0.1 (#11)   | 0.062 (#14) | 0.107 (#9)  |
| Vende a mercados regionales/Lima | 0.106 (#9)  | 0.089 (#11) | 0.094 (#11) |
| Recibió capacitación             | 0.096 (#13) | 0.115 (#10) | 0.084 (#13) |
| Región natural                   | 0.141 (#7)  | 0.024 (#18) | 0.097 (#10) |
| Asociado                         | 0.075 (#15) | 0.118 (#9)  | 0.081 (#14) |
| Superficie total (ha)            | 0.079 (#14) | 0.064 (#13) | 0.09 (#12)  |
| Arrienda tierra                  | 0.099 (#12) | 0.071 (#12) | 0.076 (#15) |
| Nº de parcelas                   | 0.036 (#17) | 0.037 (#17) | 0.059 (#16) |
| Nº de especies pecuarias         | 0.058 (#16) | 0.042 (#15) | 0.044 (#18) |
| Usa información de precios       | 0.031 (#18) | 0.039 (#16) | 0.047 (#17) |

## Puno (713 productores en prueba)

|                           |   |SHAP| medio |
|:--------------------------|---------------:|
| Superficie cosechada (ha) |         0.4427 |
| Edad                      |         0.3201 |
| Tamaño del hogar          |         0.2577 |
| Departamento              |         0.1782 |
| Usa fertilizantes         |         0.1746 |
| Nivel educativo           |         0.165  |
| % cultivos con riego      |         0.1285 |
| Superficie total (ha)     |         0.1251 |

## Casos individuales

![](06_caso_alta_probabilidad.png)

![](07_caso_baja_probabilidad.png)

![](08_caso_puno.png)