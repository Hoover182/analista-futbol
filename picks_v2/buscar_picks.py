"""Sistema de picks v2 para TODOS los mercados de Betano que trae api-football
(1X2, doble oportunidad, handicaps, goles, totales de equipo, primer y segundo
tiempo, corners, tarjetas, resultado exacto...). Reglas del informe del
05/12/2026:

- valor = cuota de Betano x probabilidad justa - 1. Probabilidad justa por
  nivel (ver referencia.py): Pinnacle directo (valor >= 2%), derivado de
  Pinnacle (>= 3%) o consenso de otras casas (>= 4%). Mas de 10% = sospecha
  de error o de reglas distintas: se descarta.
- tarjetas y corners: ademas tienen que tener valor contra el consenso (las
  casas cuentan distinto: una sola referencia no alcanza);
- cuota de Betano entre 1,40 y 3,50;
- afuera: finales, vueltas, eliminatorias, playoffs, copas y equipos con
  menos de 10 partidos en nuestra base;
- un pick por partido, maximo 3 por dia para publicar; 1 unidad fija (1% de la
  banca). Sin combinadas ni escaleras.
- correrlo el mismo dia, cerca del partido.

Jugadores: api-football no trae cuotas de jugadores de Betano (solo de
Bet365), asi que no se pueden comparar automaticamente. Ver README.

Uso: python picks_v2/buscar_picks.py [AAAA-MM-DD] [--registrar] [--todos]
"""
import datetime as dt
import os
import re
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import api_to_csv as A  # noqa: E402
from comun import DECISIVO, RAIZ  # noqa: E402
from referencia import NIVEL_VALOR_MIN, ORDEN, precios_por_nivel  # noqa: E402

REGISTRO = os.path.join(RAIZ, "picks_v2", "registro_picks_v2.csv")
EV_MAX = 0.10
CUOTA_MIN, CUOTA_MAX = 1.40, 3.50
MAX_POR_DIA = 3
MIN_PARTIDOS = 10
COPA = re.compile(r"cup|copa|pokal|beker|ta[cç]a|coupe|coppa|trophy|shield|friendl", re.I)
DOBLE_CHEQUEO = re.compile(r"cards|corners", re.I)
ES = {"Match Winner": "Resultado", "Double Chance": "Doble oportunidad", "Home/Away": "Empate no va",
      "Asian Handicap": "Handicap asiatico", "Goals Over/Under": "Goles", "Both Teams Score": "Ambos marcan",
      "Total - Home": "Goles de {L}", "Total - Away": "Goles de {V}", "Corners Over Under": "Corners",
      "Home Corners Over/Under": "Corners de {L}", "Away Corners Over/Under": "Corners de {V}",
      "Cards Over/Under": "Tarjetas", "Home Team Total Cards": "Tarjetas de {L}", "Away Team Total Cards": "Tarjetas de {V}",
      "Corners Asian Handicap": "Handicap de corners", "Cards Asian Handicap": "Handicap de tarjetas",
      "First Half Winner": "Resultado 1er tiempo", "Goals Over/Under First Half": "Goles 1er tiempo",
      "Second Half Winner": "Resultado 2do tiempo", "Exact Score": "Resultado exacto"}


def texto(m, sel, L, V):
    base = ES.get(m, m).format(L=L, V=V)
    s = (str(sel).replace("Home", L).replace("Away", V).replace("Draw", "empate").replace("Over", "mas de")
         .replace("Under", "menos de").replace("Yes", "si").replace("No", "no"))
    return f"{base}: {s}"


def cuotas_fixture(fid):
    r = A.api_get("odds", params={"fixture": fid}).get("response", [])
    if not r:
        return {}
    return {b["name"]: {bet["name"]: {str(v["value"]): float(v["odd"]) for v in bet["values"]
                                      if _es_num(v["odd"])} for bet in b["bets"]}
            for b in r[0].get("bookmakers", [])}


def _es_num(x):
    try:
        return float(x) > 1
    except (TypeError, ValueError):
        return False


def candidatos(fecha_bog):
    d = pd.read_csv(os.path.join(RAIZ, A.CSV_SALIDA), encoding="utf-8-sig", low_memory=False)
    d["inicio"] = pd.to_datetime(d.fecha, utc=True)
    d["dia_bog"] = d.inicio.dt.tz_convert("America/Bogota").dt.date.astype(str)
    term = d[d.estado.isin(["FT", "AET", "PEN"])]
    n_prev = pd.concat([term.equipo_local, term.equipo_visitante]).value_counts()
    hoy = d[(d.estado == "NS") & (d.dia_bog == fecha_bog) & d.fixture_id.notna()].copy()
    hoy = hoy[hoy.inicio > pd.Timestamp.now(tz="UTC")]
    hoy["n_min"] = [min(n_prev.get(a, 0), n_prev.get(b, 0)) for a, b in zip(hoy.equipo_local, hoy.equipo_visitante)]
    return hoy


def evaluar(casas):
    """Todas las selecciones de Betano que cumplen las reglas, con su valor."""
    if "Betano" not in casas:
        return []
    precios = precios_por_nivel(casas)
    out = []
    for m, sels in casas["Betano"].items():
        for sel, cuota in sels.items():
            niveles = precios.get((m, sel))
            if not niveles or not (CUOTA_MIN <= cuota <= CUOTA_MAX):
                continue
            nivel = next(n for n in ORDEN if n in niveles)
            p = niveles[nivel]
            ev = cuota * p - 1
            if not (NIVEL_VALOR_MIN[nivel] <= ev <= EV_MAX):
                continue
            if DOBLE_CHEQUEO.search(m) and (nivel == "consenso" or "consenso" not in niveles
                                            or cuota * niveles["consenso"] - 1 < 0):
                continue
            out.append(dict(mercado=m, seleccion=sel, cuota_tomada=cuota, prob_justa=round(p, 4),
                            nivel=nivel, valor=round(ev, 4)))
    return out


def main(fecha_bog, registrar, todos):
    hoy = candidatos(fecha_bog)
    print(f"{len(hoy)} partidos sin empezar el {fecha_bog} (hora Colombia)")
    desc = {"copa": 0, "poca historia": 0, "decisivo": 0, "sin cuotas de Betano": 0}
    rondas = {}
    ids = hoy.fixture_id.astype(int).tolist()
    for i in range(0, len(ids), 20):
        for f in A.api_get("fixtures", params={"ids": "-".join(map(str, ids[i:i + 20]))}).get("response", []):
            rondas[f["fixture"]["id"]] = f["league"]["round"]
    picks = []
    for _, p in hoy.iterrows():
        fid = int(p.fixture_id)
        if COPA.search(p.liga):
            desc["copa"] += 1; continue
        if p.n_min < MIN_PARTIDOS:
            desc["poca historia"] += 1; continue
        if DECISIVO.search(rondas.get(fid, "")):
            desc["decisivo"] += 1; continue
        casas = cuotas_fixture(fid); time.sleep(0.15)
        sel = evaluar(casas)
        if "Betano" not in casas:
            desc["sin cuotas de Betano"] += 1; continue
        for s in sel:
            picks.append(dict(fecha_registro=pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"), fixture_id=fid,
                              inicio=p.inicio.tz_convert("America/Bogota").strftime("%H:%M"), liga=p.liga,
                              partido=f"{p.equipo_local} - {p.equipo_visitante}", ronda=rondas.get(fid, ""),
                              pick=texto(s["mercado"], s["seleccion"], p.equipo_local, p.equipo_visitante),
                              casa="Betano", stake=1, **s))
    print("Descartados:", desc)
    if not picks:
        print("Hoy no hay picks con valor. Es una respuesta valida: no se apuesta.")
        return
    t = pd.DataFrame(picks).sort_values("valor", ascending=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60)
    cols = ["inicio", "partido", "pick", "cuota_tomada", "prob_justa", "nivel", "valor"]
    if todos:
        print(f"\nTodas las selecciones con valor ({len(t)}):")
        print(t[cols].to_string(index=False))
    elegidos = t.drop_duplicates("fixture_id").head(MAX_POR_DIA)
    print(f"\nPICKS DEL DIA (1 por partido, maximo {MAX_POR_DIA}):")
    print(elegidos[cols].to_string(index=False))
    print("Apuesta: 1 unidad (1% de la banca) cada uno, por separado. Sin combinadas ni escaleras.")
    if registrar:
        cols_reg = ["fecha_registro", "fixture_id", "partido", "ronda", "mercado", "seleccion", "pick",
                    "cuota_tomada", "casa", "prob_justa", "nivel", "valor", "stake"]
        nuevo = not os.path.exists(REGISTRO)
        if not nuevo:
            viejo = pd.read_csv(REGISTRO)
            for c in cols_reg:
                if c not in viejo.columns:
                    viejo[c] = pd.NA
            viejo[cols_reg].to_csv(REGISTRO, index=False)
        elegidos[cols_reg].to_csv(REGISTRO, mode="a", header=nuevo, index=False)
        print(f"Registrados en {REGISTRO}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fecha = args[0] if args else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date().isoformat()
    try:
        main(fecha, "--registrar" in sys.argv, "--todos" in sys.argv)
    finally:
        A._imprimir_resumen_pedidos()
