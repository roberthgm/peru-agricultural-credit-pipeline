"""Exporta cada etapa de los datos a data/etapas/, en orden y en archivos Parquet.

  01_ena_2014_2024_por_anio/      ENA 2014–2024 convertida (un archivo por año)
  02_ena2025_por_modulo/          ENA 2025: las 30 tablas de módulos
  03_ena2025_juntado.parquet      ENA 2025: los 30 módulos apilados en una tabla
  04_ena2025_por_productor.parquet  ENA 2025: una fila por productor
  05_unidos_2014_2025.parquet     2014–2024 + 2025 apilados (todas las filas)
  06_productor_anio_2014_2025.parquet  una fila por productor y año
  07_poblacion_estudio.parquet    pequeños y medianos productores, objetivo + 35 variables
  08_limpio.parquet               tras las 8 reglas de limpieza (sin faltantes)
  09_muestra_modelo.parquet       muestra estratificada con columna CONJUNTO

Uso:  python src/11_exportar_etapas.py
"""

from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import duckdb
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
DB = RAIZ / "data" / "ena.duckdb"
SAL = RAIZ / "data" / "etapas"


def cargar_limpieza():
    spec = importlib.util.spec_from_file_location("limpieza", RAIZ / "src" / "07_limpieza_muestra.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main() -> None:
    SAL.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("SET memory_limit = '8GB'")
    con.execute("SET threads = 4")
    con.execute("SET preserve_insertion_order = false")
    con.execute(f"SET temp_directory = '{RAIZ / 'data' / 'tmp_duckdb'}'")
    filas = []

    def copiar_tabla(sql: str, destino: Path, nombre: str):
        con.execute(f"COPY ({sql}) TO '{destino}' (FORMAT parquet, COMPRESSION zstd)")
        n = con.execute(f"SELECT count(*) FROM read_parquet('{destino}')").fetchone()[0]
        filas.append((nombre, destino.relative_to(SAL), n))
        print(f"{nombre}: {n:,} filas", flush=True)

    # 01 · 2014–2024 por año (copia de la conversión)
    d1 = SAL / "01_ena_2014_2024_por_anio"
    d1.mkdir(exist_ok=True)
    for f in sorted((RAIZ / "data" / "interim" / "ena_2014_2024").glob("ena_*.parquet")):
        shutil.copy2(f, d1 / f.name)
    n = con.execute(f"SELECT count(*) FROM read_parquet('{d1}/ena_*.parquet')").fetchone()[0]
    filas.append(("ENA 2014–2024 por año", d1.relative_to(SAL), n))
    print(f"01: {n:,} filas", flush=True)

    # 02 · 2025 por módulo
    d2 = SAL / "02_ena2025_por_modulo"
    d2.mkdir(exist_ok=True)
    total = 0
    for (t,) in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='raw' AND table_type='BASE TABLE' ORDER BY 1").fetchall():
        con.execute(f"COPY raw.{t} TO '{d2 / (t + '.parquet')}' (FORMAT parquet, COMPRESSION zstd)")
        total += con.execute(f"SELECT count(*) FROM raw.{t}").fetchone()[0]
    filas.append(("ENA 2025 por módulo (30 tablas)", d2.relative_to(SAL), total))
    print(f"02: {total:,} filas", flush=True)

    copiar_tabla("SELECT * FROM final.ena_2025_apilada", SAL / "03_ena2025_juntado.parquet", "ENA 2025 juntado")
    copiar_tabla("SELECT * FROM final.ena_2025_productor", SAL / "04_ena2025_por_productor.parquet", "ENA 2025 por productor")
    copiar_tabla("SELECT * FROM stg.apilada_2014_2025", SAL / "05_unidos_2014_2025.parquet", "2014–2024 + 2025 unidos")
    copiar_tabla("SELECT * FROM final.productor_anio", SAL / "06_productor_anio_2014_2025.parquet", "Productor-año 2014–2025")
    copiar_tabla("SELECT * FROM final.modelo_credito", SAL / "07_poblacion_estudio.parquet", "Población de estudio")
    con.close()

    # 08 · limpio (mismas reglas que src/07_limpieza_muestra.py)
    lim = cargar_limpieza()
    dicc = pd.read_csv(RAIZ / "docs" / "variables_modelo_credito.csv")
    predictores = dicc[~dicc.tipo.isin(["id", "peso", "objetivo"])].variable.tolist()
    limpio, _ = lim.limpiar(pd.read_parquet(RAIZ / "data" / "processed" / "modelo_credito.parquet"), predictores)
    limpio.to_parquet(SAL / "08_limpio.parquet", index=False)
    filas.append(("Limpio (8 reglas)", Path("08_limpio.parquet"), len(limpio)))
    print(f"08: {len(limpio):,} filas", flush=True)

    # 09 · muestra del modelo
    shutil.copy2(RAIZ / "data" / "processed" / "modelo_credito_50k.parquet", SAL / "09_muestra_modelo.parquet")
    n = len(pd.read_parquet(SAL / "09_muestra_modelo.parquet", columns=["CONJUNTO"]))
    filas.append(("Muestra del modelo", Path("09_muestra_modelo.parquet"), n))

    # Índice
    lineas = ["# Etapas de los datos", "", "Cada archivo es el resultado de una etapa, en orden. Generado por `src/11_exportar_etapas.py`.", "",
              "| Etapa | Archivo o carpeta | Filas |", "|---|---|---|"]
    lineas += [f"| {e} | `{a}` | {n:,} |" for e, a, n in filas]
    lineas += ["", "Leer en Python:", "", "```python", "import pandas as pd",
               "df = pd.read_parquet('data/etapas/06_productor_anio_2014_2025.parquet')", "```"]
    (SAL / "00_LEEME.md").write_text("\n".join(lineas), encoding="utf-8")
    shutil.rmtree(RAIZ / "data" / "tmp_duckdb", ignore_errors=True)
    print("Listo ->", SAL)


if __name__ == "__main__":
    main()
