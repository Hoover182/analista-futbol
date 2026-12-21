"""Cuotas de cierre: guarda las ultimas cuotas que api-football tiene de cada
partido ya jugado (su ultima actualizacion es ~1 hora antes del inicio).

Sirve para medir CLV (closing line value): si la cuota que tomamos es mejor
que la cuota justa de cierre de Pinnacle, el pick tenia valor, salga o no.
api-football guarda las cuotas ~7 dias despues del partido: hay que bajarlas
antes de que se borren. Un archivo por dia: cierres/AAAA-MM-DD.csv.gz.

Uso: python cuotas_cierre.py [AAAA-MM-DD ...]   (sin fechas: ayer y anteayer, UTC)
"""
import datetime as dt
import os
import re
import sys
import time

import pandas as pd

import api_to_csv as A

CASAS = {4: "Pinnacle", 32: "Betano", 11: "1xBet", 8: "Bet365"}
MERCADOS = {"Match Winner", "Double Chance", "Goals Over/Under", "Both Teams Score",
            "Home Team Score a Goal", "Away Team Score a Goal"}
# Extra (Hoover 20/12): corners, tarjetas, handicap y goles por equipo, para medirlos contra Pinnacle como 1X2/goles.
# Solo Pinnacle y las casas donde apostamos (Betano, Bet365); sin primer/segundo tiempo. Archivo aparte
# (cierres/extra/AAAA-MM-DD.csv.gz) para no cambiar lo que leen medir_clv y los backtests.
EXTRA = re.compile(r"Corner|Card|^Total - (Home|Away)$|^Asian Handicap$", re.I)
MITAD = re.compile(r"First Half|1st Half|Second Half|2nd Half", re.I)
CASAS_EXTRA = {"Pinnacle", "Betano", "Bet365"}
CARPETA = "cierres"
EXTRA_DIR = os.path.join(CARPETA, "extra")
COMPLETOS = os.path.join(CARPETA, "completos")  # todas las casas y mercados, solo partidos con pick
REGISTRO = os.path.join("picks_v2", "registro_picks_v2.csv")


def filas_de_respuesta(response, extra=None):
    """Filas de los MERCADOS de siempre; si se pasa una lista `extra`, agrega ahi las de los mercados extra."""
    filas = []
    for f in response:
        base = {"fixture_id": f["fixture"]["id"], "inicio": f["fixture"]["date"],
                "liga": f["league"]["name"], "actualizada": f.get("update")}
        for b in f.get("bookmakers", []):
            casa = CASAS.get(b["id"])
            if not casa:
                continue
            for bet in b.get("bets", []):
                if bet["name"] in MERCADOS:
                    destino = filas
                elif (extra is not None and casa in CASAS_EXTRA and EXTRA.search(bet["name"])
                      and not MITAD.search(bet["name"])):
                    destino = extra
                else:
                    continue
                for v in bet.get("values", []):
                    try:
                        cuota = float(v["odd"])
                    except (TypeError, ValueError):
                        continue
                    destino.append({**base, "casa": casa, "mercado": bet["name"],
                                    "seleccion": str(v["value"]), "cuota": cuota})
    return filas


def guardar_completos(response, con_pick):
    import gzip, json
    os.makedirs(COMPLETOS, exist_ok=True)
    for f in response:
        fid = f["fixture"]["id"]
        if fid in con_pick:
            with gzip.open(os.path.join(COMPLETOS, f"{fid}.json.gz"), "wt", encoding="utf-8") as fh:
                json.dump(f, fh)


def ids_con_pick():
    if not os.path.exists(REGISTRO):
        return set()
    return set(pd.read_csv(REGISTRO).fixture_id.dropna().astype(int))


def bajar_dia(fecha, con_pick=frozenset(), extra=None):
    filas, pagina, total = [], 1, 1
    while pagina <= total:
        data = A.api_get("odds", params={"date": fecha, "page": pagina})
        if not data:
            break
        total = data.get("paging", {}).get("total", 1)
        filas += filas_de_respuesta(data.get("response", []), extra)
        guardar_completos(data.get("response", []), con_pick)
        pagina += 1
        time.sleep(0.2)
    return pd.DataFrame(filas)


def ids_seguidos():
    """Solo partidos que estan en nuestro CSV: el resto no lo usamos y ocupa
    ~7 veces mas (~350 KB por dia contra ~50 KB)."""
    d = pd.read_csv(A.CSV_SALIDA, usecols=["fixture_id"], encoding="utf-8-sig")
    return set(d.fixture_id.dropna().astype(int))


def main(fechas):
    os.makedirs(CARPETA, exist_ok=True)
    seguidos = ids_seguidos()
    con_pick = ids_con_pick()
    for fecha in fechas:
        extra = []
        df = bajar_dia(fecha, con_pick, extra)
        guardar(pd.DataFrame(extra), os.path.join(EXTRA_DIR, f"{fecha}.csv.gz"), seguidos, f"{fecha} extra")
        if not df.empty:
            df = df[df.fixture_id.isin(seguidos)]
        ruta = os.path.join(CARPETA, f"{fecha}.csv.gz")
        if df.empty:
            print(f"{fecha}: sin cuotas (no se escribe nada)")
            continue
        if os.path.exists(ruta):  # no perder lo ya guardado si hoy la API trae menos
            viejo = pd.read_csv(ruta)
            viejo = viejo[~viejo.fixture_id.isin(df.fixture_id) & viejo.fixture_id.isin(seguidos)]
            df = pd.concat([viejo, df], ignore_index=True)
        df.sort_values(["fixture_id", "casa", "mercado", "seleccion"]).to_csv(ruta, index=False, compression="gzip")
        print(f"{fecha}: {df.fixture_id.nunique()} partidos, {len(df)} cuotas, "
              f"Pinnacle en {df[df.casa == 'Pinnacle'].fixture_id.nunique()}")


def guardar(df, ruta, seguidos, nombre):
    """Igual que la tabla principal: solo partidos seguidos, sin perder lo ya guardado."""
    if not df.empty:
        df = df[df.fixture_id.isin(seguidos)]
    if df.empty:
        print(f"{nombre}: sin cuotas")
        return
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if os.path.exists(ruta):
        viejo = pd.read_csv(ruta)
        viejo = viejo[~viejo.fixture_id.isin(df.fixture_id) & viejo.fixture_id.isin(seguidos)]
        df = pd.concat([viejo, df], ignore_index=True)
    df.sort_values(["fixture_id", "casa", "mercado", "seleccion"]).to_csv(ruta, index=False, compression="gzip")
    print(f"{nombre}: {df.fixture_id.nunique()} partidos, {len(df)} cuotas, "
          f"Pinnacle en {df[df.casa == 'Pinnacle'].fixture_id.nunique()}")


if __name__ == "__main__":
    hoy = dt.datetime.now(dt.timezone.utc).date()
    fechas = sys.argv[1:] or [(hoy - dt.timedelta(days=d)).isoformat() for d in (2, 1)]
    try:
        main(fechas)
    finally:
        A._imprimir_resumen_pedidos()
