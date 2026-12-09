"""Fase 1b · Carga la ENA 2025 (30 tablas por capítulo) en DuckDB y la junta.

Crea / actualiza data/ena.duckdb con:

  raw.<tabla>                 cada CSV de 2025 tal cual (+ columna TABLA)
  raw.ena_2014_2024           vista sobre data/interim/ena_2014_2024/*.parquet
  ref.variables_2014_2024     diccionario de variables
  ref.etiquetas_2014_2024     etiquetas de valor
  ref.tablas_2025             inventario de tablas 2025 (filas, productores, nivel)
  ref.tipos_2025              tipo final de cada columna 2025 y por qué
  final.ena_2025_apilada      las 30 tablas apiladas (UNION ALL BY NAME), mismo formato que 2014–2024
  final.ena_2025_productor    una fila por productor: carátula + capítulos de nivel productor
                              + conteo de registros en los capítulos con varias filas

Tipos: todo se lee como texto y luego
  - si la columna existe en 2014–2024 como numérica y todos sus valores se pueden convertir
    (y no son códigos con cero a la izquierda) -> DOUBLE
  - en otro caso -> VARCHAR (p. ej. CCDD, NSEGM, ESTRATO '030231003').

Uso:  python src/02_ena2025_duckdb.py
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
DB = RAIZ / "data" / "ena.duckdb"
PARQUET_HIST = RAIZ / "data" / "interim" / "ena_2014_2024"
REF = RAIZ / "data" / "interim" / "ref"
LLAVE = ["NSEGM", "ID_PROD", "UA"]

# Capítulos con una sola fila por productor (verificado: filas == productores únicos)
NIVEL_PRODUCTOR = [
    "cap100a_01", "cap100b_01", "cap300ab", "cap500ab",
    "cap600", "cap700", "cap800", "cap900", "cap1000",
]


def nombre_tabla(csv: Path) -> str:
    """'01_CAP100A_01.csv' -> 'cap100a_01'."""
    return re.sub(r"^\d+_", "", csv.stem).lower()


def q(c: str) -> str:
    return '"' + c.replace('"', '""') + '"'


def main() -> None:
    t0 = time.time()
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB))
    tmp = RAIZ / "data" / "tmp_duckdb"
    con.execute("SET memory_limit = '8GB'")
    con.execute("SET threads = 4")
    con.execute("SET preserve_insertion_order = false")
    con.execute(f"SET temp_directory = '{tmp}'")
    for s in ("raw", "ref", "final"):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {s}")

    # ── Referencias e histórico ─────────────────────────────────────────────
    con.execute(f"CREATE OR REPLACE TABLE ref.variables_2014_2024 AS SELECT * FROM '{REF}/ena_2014_2024_variables.parquet'")
    con.execute(f"CREATE OR REPLACE TABLE ref.etiquetas_2014_2024 AS SELECT * FROM '{REF}/ena_2014_2024_etiquetas_valor.parquet'")
    con.execute(f"CREATE OR REPLACE VIEW raw.ena_2014_2024 AS SELECT * FROM read_parquet('{PARQUET_HIST}/ena_*.parquet')")
    tipo_hist = dict(con.execute("SELECT variable, tipo FROM ref.variables_2014_2024").fetchall())

    # ── Carga de los 30 CSV como texto ──────────────────────────────────────
    csvs = sorted(RAIZ.glob("1036-Modulo*/1036-Modulo*/*.csv"))
    print(f"{len(csvs)} archivos CSV de 2025")
    tablas, tipos = [], []
    for csv in csvs:
        t = nombre_tabla(csv)
        con.execute(f"""
            CREATE OR REPLACE TEMP TABLE _txt AS
            SELECT * FROM read_csv('{csv}', header=true, all_varchar=true, sample_size=-1)
        """)
        cols = [r[0] for r in con.execute("DESCRIBE _txt").fetchall()]

        exprs = []
        for c in cols:
            nulos_texto = f"NULLIF(TRIM({q(c)}), '')"
            if tipo_hist.get(c) == "double":
                fallan, ceros = con.execute(f"""
                    SELECT count(*) FILTER (WHERE {nulos_texto} IS NOT NULL AND TRY_CAST({nulos_texto} AS DOUBLE) IS NULL),
                           count(*) FILTER (WHERE regexp_matches({q(c)}, '^0[0-9]'))
                    FROM _txt
                """).fetchone()
                if fallan == 0 and ceros == 0:
                    exprs.append(f"CAST({nulos_texto} AS DOUBLE) AS {q(c)}")
                    tipos.append((t, c, "DOUBLE", "numérica en 2014–2024"))
                    continue
                motivo = f"numérica en 2014–2024 pero {fallan} valores no numéricos / {ceros} con cero inicial"
            elif tipo_hist.get(c) == "string":
                motivo = "texto en 2014–2024"
            else:
                motivo = "nueva en 2025"
            exprs.append(f"{nulos_texto} AS {q(c)}")
            tipos.append((t, c, "VARCHAR", motivo))

        con.execute(f"""
            CREATE OR REPLACE TABLE raw.{t} AS
            SELECT '{t.upper()}' AS TABLA, {', '.join(exprs)} FROM _txt
        """)
        filas, prods = con.execute(
            f"SELECT count(*), count(DISTINCT ({', '.join(LLAVE)})) FROM raw.{t}"
        ).fetchone()
        tablas.append((t, csv.parent.name, filas, prods, len(cols)))
        print(f"  raw.{t:<16} {filas:>8,} filas  {prods:>6,} productores  {len(cols):>4} cols")

    con.execute("CREATE OR REPLACE TABLE ref.tablas_2025 (tabla VARCHAR, modulo VARCHAR, filas BIGINT, productores BIGINT, columnas INT)")
    con.executemany("INSERT INTO ref.tablas_2025 VALUES (?, ?, ?, ?, ?)", tablas)
    con.execute("ALTER TABLE ref.tablas_2025 ADD COLUMN nivel VARCHAR")
    con.execute("UPDATE ref.tablas_2025 SET nivel = CASE WHEN filas = productores THEN 'productor' ELSE 'varias filas por productor' END")
    con.execute("CREATE OR REPLACE TABLE ref.tipos_2025 (tabla VARCHAR, variable VARCHAR, tipo VARCHAR, motivo VARCHAR)")
    con.executemany("INSERT INTO ref.tipos_2025 VALUES (?, ?, ?, ?)", tipos)

    # Una misma columna debe tener el mismo tipo en todas las tablas para poder apilarlas
    conflictos = con.execute("""
        SELECT variable, string_agg(DISTINCT tipo, ',') FROM ref.tipos_2025
        GROUP BY variable HAVING count(DISTINCT tipo) > 1
    """).fetchall()
    for var, _ in conflictos:  # se unifican como texto
        for (t,) in con.execute("SELECT tabla FROM ref.tipos_2025 WHERE variable = ? AND tipo = 'DOUBLE'", [var]).fetchall():
            con.execute(f"ALTER TABLE raw.{t} ALTER {q(var)} TYPE VARCHAR")
        con.execute("UPDATE ref.tipos_2025 SET tipo='VARCHAR', motivo = motivo || ' (unificada a texto)' WHERE variable = ?", [var])
    if conflictos:
        print(f"  {len(conflictos)} columnas con tipo distinto entre tablas -> VARCHAR: {[v for v, _ in conflictos]}")

    # ── Dataset único 1: apilado (mismo formato que 2014–2024) ──────────────
    # Se crea la estructura con todas las columnas y se inserta tabla por tabla
    # (apilar y ordenar 2.1 M filas x 1,330 columnas de golpe agota la memoria).
    nombres = [t for t, *_ in tablas]
    union = "\nUNION ALL BY NAME\n".join(f"SELECT * FROM raw.{t}" for t in nombres)
    con.execute(f"CREATE OR REPLACE TABLE final.ena_2025_apilada AS SELECT * FROM ({union}) LIMIT 0")
    for t in nombres:
        con.execute(f"INSERT INTO final.ena_2025_apilada BY NAME SELECT * FROM raw.{t}")

    # ── Dataset único 2: una fila por productor ─────────────────────────────
    base = "raw.caratula"
    usadas = {r[0] for r in con.execute("DESCRIBE raw.caratula").fetchall()}
    selects, joins = ["c.*"], []
    for i, t in enumerate(NIVEL_PRODUCTOR):
        cols = [r[0] for r in con.execute(f"DESCRIBE raw.{t}").fetchall()]
        nuevas = [c for c in cols if c not in usadas and c != "TABLA"]
        usadas.update(nuevas)
        selects += [f"t{i}.{q(c)}" for c in nuevas]
        joins.append(f"LEFT JOIN raw.{t} t{i} USING ({', '.join(LLAVE)})")
    multi = [t for t, _, f, p, _ in tablas if f != p and t not in ("caratula",)]
    for t in multi:
        selects.append(f"COALESCE(n_{t}.n, 0) AS N_{t.upper()}")
        joins.append(f"LEFT JOIN (SELECT {', '.join(LLAVE)}, count(*) AS n FROM raw.{t} GROUP BY ALL) n_{t} USING ({', '.join(LLAVE)})")
    con.execute(f"""
        CREATE OR REPLACE TABLE final.ena_2025_productor AS
        SELECT {', '.join(selects)}
        FROM {base} c
        {' '.join(joins)}
        ORDER BY NSEGM, ID_PROD, UA
    """)

    # ── Resumen ─────────────────────────────────────────────────────────────
    for t in ("final.ena_2025_apilada", "final.ena_2025_productor"):
        f, c = con.execute(f"SELECT count(*), (SELECT count(*) FROM (DESCRIBE {t})) FROM {t}").fetchone()
        print(f"{t}: {f:,} filas x {c} columnas")
    con.close()
    print(f"Listo en {(time.time() - t0) / 60:.1f} min -> {DB}")


if __name__ == "__main__":
    main()
