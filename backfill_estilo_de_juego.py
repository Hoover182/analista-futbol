"""Backfill de las columnas de estilo de juego (pases, tiros por zona,
fueras de juego, formacion y minutos de gol) para partidos ya terminados.

Usa /fixtures?ids= (hasta 20 partidos por pedido): esa respuesta trae
statistics, events y lineups juntos, asi que ~17.000 partidos cuestan ~850
pedidos. Solo escribe columnas de estilo: no toca goles, corners, tiros ni
nada que ya use el modelo. Resumible: cada corrida toma solo los partidos
que siguen sin pases ni formacion ni minutos de gol.

Uso: python backfill_estilo_de_juego.py [--desde 2025-08-01] [--max-pedidos 1500]
"""
import argparse
import time

import pandas as pd

import api_to_csv as A

GUARDADO_CADA = 50  # pedidos


def columnas_desde_fixture(f):
    local = A.normalizar_nombre_equipo(f["teams"]["home"]["name"])
    fila = {}
    fila.update(A.extraer_estadisticas_estilo(f.get("statistics"), local))
    fila.update(A.extraer_formaciones(f.get("lineups"), local))
    mitad = A.calcular_datos_mitad(f.get("events") or [], local)
    gl, gv = f["goals"]["home"], f["goals"]["away"]
    cuadra = (mitad["goles_local_1t"] + mitad["goles_local_2t"] == gl and
              mitad["goles_visitante_1t"] + mitad["goles_visitante_2t"] == gv)
    # Mismo control que construir_fila(): si los eventos no suman el
    # marcador (o la API no trae eventos y hubo goles), no se inventan minutos.
    fila["minutos_goles_local"] = mitad["minutos_goles_local"] if cuadra else None
    fila["minutos_goles_visitante"] = mitad["minutos_goles_visitante"] if cuadra else None
    return fila


def pendientes(df, desde):
    for c in A.COLUMNAS_ESTILO + A.COLUMNAS_PARTIDO_ESTILO:
        if c not in df.columns:
            df[c] = pd.NA
    ft = df[df.estado.isin(["FT", "AET", "PEN"]) & (df.fecha >= desde) & df.fixture_id.notna()]
    vacio = ft.pases_total_local.isna() & ft.formacion_local.isna() & ft.minutos_goles_local.isna()
    return ft[vacio].sort_values("fecha", ascending=False).fixture_id.astype(int).tolist()


def guardar(df):
    df.to_csv(A.CSV_SALIDA, index=False, encoding="utf-8-sig")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default="2025-08-01")
    ap.add_argument("--max-pedidos", type=int, default=1500)
    args = ap.parse_args()

    df = pd.read_csv(A.CSV_SALIDA, encoding="utf-8-sig", low_memory=False)
    for c in ("formacion_local", "formacion_visitante", "minutos_goles_local", "minutos_goles_visitante"):
        if c in df.columns:
            df[c] = df[c].astype("object")
    ids = pendientes(df, args.desde)
    print(f"Partidos pendientes desde {args.desde}: {len(ids)}")
    fila_de = {int(fid): i for i, fid in df.fixture_id.items() if pd.notna(fid)}

    pedidos = llenos = 0
    for i in range(0, len(ids), A.LOTE_IDS_RESYNC):
        if pedidos >= args.max_pedidos:
            print("Tope de pedidos alcanzado; correr de nuevo para seguir")
            break
        lote = ids[i:i + A.LOTE_IDS_RESYNC]
        data = A.api_get("fixtures", params={"ids": "-".join(map(str, lote))})
        pedidos += 1
        for f in data.get("response", []):
            idx = fila_de.get(f["fixture"]["id"])
            if idx is None:
                continue
            for col, val in columnas_desde_fixture(f).items():
                if val is not None:
                    df.at[idx, col] = val
            llenos += 1
        if pedidos % GUARDADO_CADA == 0:
            guardar(df)
            print(f"  {pedidos} pedidos, {llenos} partidos procesados")
        time.sleep(0.15)

    guardar(df)
    print(f"Listo: {pedidos} pedidos, {llenos} partidos procesados")


if __name__ == "__main__":
    try:
        main()
    finally:
        A._imprimir_resumen_pedidos()
