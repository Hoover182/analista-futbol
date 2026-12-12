"""Control antes de subir la descarga diaria: compara futbol_partidos.csv con el
de HEAD y sale con 1 si se perdieron partidos, resultados o estadisticas.

Nacio el 01/12/2026: una corrida con 429 dejo vacias las stats de ~42 partidos.
Uso: python verificar_descarga.py   (antes del commit)
"""
import io
import subprocess
import sys

import pandas as pd

TERMINADOS = ("FT", "AET", "PEN")
STATS = ["corners_local", "corners_visitante", "tiros_arco_local", "tiros_arco_visitante",
         "tiros_total_local", "tiros_total_visitante", "posesion_local", "posesion_visitante"]
MAX_SIN_STATS = 3   # la API corrige alguno a mano; mas que esto es una falla


def problemas(antes, despues):
    a = antes[antes["fixture_id"].notna()].drop_duplicates("fixture_id").set_index("fixture_id")
    b = despues[despues["fixture_id"].notna()].drop_duplicates("fixture_id").set_index("fixture_id")
    out = []
    perdidos = a.index.difference(b.index)
    if len(perdidos):
        out.append(f"{len(perdidos)} partidos desaparecieron")
    i = a.index.intersection(b.index)
    a, b = a.loc[i], b.loc[i]
    ter = a["estado"].isin(TERMINADOS)
    sin_gol = ter & a["goles_local"].notna() & (b["goles_local"].isna() | b["goles_visitante"].isna())
    if sin_gol.any():
        out.append(f"{int(sin_gol.sum())} terminados perdieron el resultado")
    cols = [c for c in STATS if c in a.columns and c in b.columns]
    x = a[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    y = b[cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    sin_stats = ter & (x > 0) & ~(y > 0)
    vacios = int(sin_stats.sum())
    if vacios > MAX_SIN_STATS:
        ids = ", ".join(str(int(i)) for i in sin_stats[sin_stats].index[:15])
        out.append(f"{vacios} terminados perdieron sus estadisticas (fixture_id {ids})")
    return out


def main():
    antes = pd.read_csv(io.BytesIO(subprocess.check_output(["git", "show", "HEAD:futbol_partidos.csv"])), low_memory=False)
    despues = pd.read_csv("futbol_partidos.csv", low_memory=False)
    mal = problemas(antes, despues)
    for m in mal:
        print(f"::error::{m}")
    if not mal:
        print("Descarga OK: sin partidos, resultados ni estadisticas perdidas.")
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
