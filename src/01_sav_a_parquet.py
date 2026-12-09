"""Fase 1 · Convierte ENA_2014_2024.sav a Parquet (un archivo por año).

- Lee el .sav por bloques (no carga los 3.8 M de filas en memoria).
- Valores perdidos de SPSS -> null (pyreadstat ya los entrega como NaN).
- Textos vacíos -> null.
- Textos con bytes UTF-8 inválidos (truncados por SPSS en medio de una tilde)
  se reparan; cada reparación se cuenta en el log.
- Esquema fijo para todos los años: numéricas -> float64, texto -> string.
- Guarda además los diccionarios: etiquetas de variables y de valores.

Uso:
    python src/01_sav_a_parquet.py                 # conversión completa
    python src/01_sav_a_parquet.py --limite 50000  # prueba rápida
"""

from __future__ import annotations

import argparse
import collections
import json
import time
from functools import partial
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pyreadstat

RAIZ = Path(__file__).resolve().parents[1]
SAV = RAIZ / "ENA_2014_2024_descomprimido" / "ENA_2014_2024.sav"
SALIDA = RAIZ / "data" / "interim" / "ena_2014_2024"
REF = RAIZ / "data" / "interim" / "ref"

reparaciones: collections.Counter = collections.Counter()


def reparar_texto(s: str) -> str:
    """El archivo declara UTF-8 pero se lee como latin1 para no fallar.
    Se reconstruyen los bytes y se decodifican como UTF-8; si el final está
    truncado en medio de un carácter, se recortan hasta 3 bytes."""
    b = s.encode("latin1")
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        pass
    for j in (1, 2, 3):
        try:
            texto = b[:-j].decode("utf-8")
        except UnicodeDecodeError:
            continue
        reparaciones["utf8_truncado"] += 1
        return texto
    reparaciones["latin1"] += 1
    return s  # no es UTF-8 válido: se deja la lectura latin1


def esquema(meta) -> pa.Schema:
    campos = []
    for col in meta.column_names:
        t = meta.readstat_variable_types[col]
        campos.append(pa.field(col, pa.string() if t == "string" else pa.float64()))
    return pa.schema(campos)


def limpiar_bloque(df: pd.DataFrame, cols_texto: list[str]) -> pd.DataFrame:
    for c in cols_texto:
        s = df[c]
        unicos = s.dropna().unique()
        mapa = {u: (reparar_texto(u).strip() or None) for u in unicos}
        df[c] = s.map(mapa)
    return df


def guardar_diccionarios(meta) -> None:
    REF.mkdir(parents=True, exist_ok=True)
    variables = pd.DataFrame(
        {
            "variable": meta.column_names,
            "etiqueta": [reparar_texto(meta.column_names_to_labels.get(c) or "") for c in meta.column_names],
            "tipo": [meta.readstat_variable_types[c] for c in meta.column_names],
            "formato_spss": [meta.original_variable_types[c] for c in meta.column_names],
        }
    )
    variables.to_parquet(REF / "ena_2014_2024_variables.parquet", index=False)

    filas = [
        {"variable": var, "valor": float(v) if not isinstance(v, str) else None,
         "valor_txt": v if isinstance(v, str) else None, "etiqueta": reparar_texto(str(l))}
        for var, d in meta.variable_value_labels.items()
        for v, l in d.items()
    ]
    pd.DataFrame(filas).to_parquet(REF / "ena_2014_2024_etiquetas_valor.parquet", index=False)
    print(f"Diccionarios: {len(variables)} variables, {len(filas)} etiquetas de valor -> {REF}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0, help="máximo de filas (0 = todas)")
    ap.add_argument("--bloque", type=int, default=200_000)
    args = ap.parse_args()

    _, meta = pyreadstat.read_sav(str(SAV), metadataonly=True, encoding="latin1")
    sch = esquema(meta)
    cols_texto = [c for c in meta.column_names if meta.readstat_variable_types[c] == "string"]
    total = args.limite or meta.number_rows
    print(f"{SAV.name}: {meta.number_rows:,} filas x {meta.number_columns} columnas -> leyendo {total:,}")

    guardar_diccionarios(meta)

    destino = SALIDA if not args.limite else SALIDA.with_name("ena_2014_2024_prueba")
    destino.mkdir(parents=True, exist_ok=True)
    for viejo in destino.glob("*.parquet"):
        viejo.unlink()

    escritores: dict[int, pq.ParquetWriter] = {}
    filas_anio: collections.Counter = collections.Counter()
    leidas, t0 = 0, time.time()

    # read_file_in_chunks relee los metadatos sin pasar `encoding`, por eso se fija aquí.
    leer_sav = partial(pyreadstat.read_sav, encoding="latin1", disable_datetime_conversion=True)
    lector = pyreadstat.read_file_in_chunks(
        leer_sav, str(SAV), chunksize=args.bloque, limit=args.limite,
    )
    for df, _ in lector:
        if leidas >= total:
            break
        df = df.iloc[: total - leidas]  # pyreadstat no recorta el último bloque al usar `limit`
        df = limpiar_bloque(df, cols_texto)
        for anio, parte in df.groupby("ANIO", sort=False):
            anio = int(anio)
            if anio not in escritores:
                escritores[anio] = pq.ParquetWriter(
                    destino / f"ena_{anio}.parquet", sch, compression="zstd"
                )
            tabla = pa.Table.from_pandas(parte, schema=sch, preserve_index=False)
            escritores[anio].write_table(tabla, row_group_size=args.bloque)
            filas_anio[anio] += len(parte)
        leidas += len(df)
        seg = time.time() - t0
        print(f"  {leidas:>9,}/{total:,} filas  {seg/60:5.1f} min  "
              f"(faltan ~{seg / leidas * (total - leidas) / 60:4.1f} min)", flush=True)

    for w in escritores.values():
        w.close()

    resumen = {
        "filas_leidas": leidas,
        "filas_esperadas": total,
        "filas_por_anio": dict(sorted(filas_anio.items())),
        "reparaciones_texto": dict(reparaciones),
        "minutos": round((time.time() - t0) / 60, 1),
    }
    (destino / "_resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False))
    print(json.dumps(resumen, indent=2, ensure_ascii=False))
    if leidas != total:
        raise SystemExit(f"ERROR: se leyeron {leidas:,} filas, se esperaban {total:,}")


if __name__ == "__main__":
    main()
