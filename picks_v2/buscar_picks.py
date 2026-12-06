"""Sistema de picks v2: busca apuestas donde Betano paga mas que la cuota
justa de Pinnacle (la referencia de los profesionales), con las reglas del
informe del 05/12/2026:

- valor contra Pinnacle sin margen entre 2% y 10% (mas de 10% suele ser error);
- cuota de Betano entre 1,40 y 3,50;
- afuera: finales, vueltas, eliminatorias, playoffs, copas y equipos con
  menos de 10 partidos en nuestra base;
- un pick por partido, maximo 3 por dia, apuesta fija de 1 unidad (1% de la banca);
- correrlo el mismo dia, lo mas cerca posible del partido: el valor se va
  achicando a medida que se acerca el cierre.

Uso: python picks_v2/buscar_picks.py [AAAA-MM-DD] [--registrar]
(fecha en hora de Colombia; sin fecha: hoy)
"""
import datetime as dt
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import api_to_csv as A  # noqa: E402
from comun import DECISIVO, RAIZ, prob_justa  # noqa: E402
from medir_clv import REGISTRO  # noqa: E402

EV_MIN, EV_MAX = 0.02, 0.10
CUOTA_MIN, CUOTA_MAX = 1.40, 3.50
MAX_POR_DIA = 3
MIN_PARTIDOS = 10
MERCADOS = ("Match Winner", "Double Chance", "Goals Over/Under")
COPA = __import__("re").compile(r"cup|copa|pokal|beker|ta[cç]a|coupe|coppa|trophy|shield|friendl", __import__("re").I)
NOMBRE = {"Home": "gana {L}", "Draw": "empate", "Away": "gana {V}", "Home/Draw": "{L} o empate",
          "Draw/Away": "{V} o empate", "Home/Away": "no hay empate"}


def texto(sel, L, V):
    if sel in NOMBRE:
        return NOMBRE[sel].format(L=L, V=V)
    lado, linea = sel.split()
    return f"{'mas' if lado == 'Over' else 'menos'} de {linea} goles"


def cuotas_fixture(fid):
    r = A.api_get("odds", params={"fixture": fid}).get("response", [])
    out = {}
    if not r:
        return out
    for b in r[0].get("bookmakers", []):
        casa = {4: "Pinnacle", 32: "Betano"}.get(b["id"])
        if casa:
            out[casa] = {bet["name"]: {str(v["value"]): float(v["odd"]) for v in bet["values"]}
                         for bet in b["bets"] if bet["name"] in MERCADOS}
    return out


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


def main(fecha_bog, registrar):
    hoy = candidatos(fecha_bog)
    print(f"{len(hoy)} partidos sin empezar el {fecha_bog} (hora Colombia)")
    descartes = {"copa": 0, "poca historia": 0, "decisivo": 0, "sin Pinnacle/Betano": 0}
    rondas = {}
    ids = hoy.fixture_id.astype(int).tolist()
    for i in range(0, len(ids), 20):
        for f in A.api_get("fixtures", params={"ids": "-".join(map(str, ids[i:i + 20]))}).get("response", []):
            rondas[f["fixture"]["id"]] = f["league"]["round"]
    picks = []
    for _, p in hoy.iterrows():
        fid = int(p.fixture_id)
        if COPA.search(p.liga):
            descartes["copa"] += 1; continue
        if p.n_min < MIN_PARTIDOS:
            descartes["poca historia"] += 1; continue
        if DECISIVO.search(rondas.get(fid, "")):
            descartes["decisivo"] += 1; continue
        c = cuotas_fixture(fid); time.sleep(0.15)
        if "Pinnacle" not in c or "Betano" not in c:
            descartes["sin Pinnacle/Betano"] += 1; continue
        mejores = []
        for merc, sels in c["Betano"].items():
            for sel, cuota in sels.items():
                if merc == "Goals Over/Under" and sel.split()[-1] not in ("1.5", "2.5", "3.5"):
                    continue
                pj = prob_justa(c["Pinnacle"], merc, sel)
                if pd.isna(pj):
                    continue
                ev = cuota * pj - 1
                if EV_MIN <= ev <= EV_MAX and CUOTA_MIN <= cuota <= CUOTA_MAX:
                    mejores.append((ev, merc, sel, cuota, pj))
        if mejores:
            ev, merc, sel, cuota, pj = max(mejores)
            picks.append(dict(fecha_registro=pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
                              fixture_id=fid, inicio=p.inicio.tz_convert("America/Bogota").strftime("%H:%M"),
                              liga=p.liga, partido=f"{p.equipo_local} - {p.equipo_visitante}",
                              ronda=rondas.get(fid, ""), mercado=merc, seleccion=sel,
                              pick=texto(sel, p.equipo_local, p.equipo_visitante),
                              cuota_tomada=cuota, casa="Betano", prob_justa=round(pj, 4), valor=round(ev, 4), stake=1))
    print("Descartados:", descartes)
    if not picks:
        print("Hoy no hay picks con valor. Es una respuesta valida: no se apuesta.")
        return
    t = pd.DataFrame(picks).sort_values("valor", ascending=False).head(MAX_POR_DIA)
    pd.set_option("display.width", 220)
    print(t[["inicio", "liga", "partido", "pick", "cuota_tomada", "prob_justa", "valor"]].to_string(index=False))
    print("Apuesta: 1 unidad (1% de la banca) cada uno, por separado. Sin combinadas ni escaleras.")
    if registrar:
        cols = ["fecha_registro", "fixture_id", "partido", "ronda", "mercado", "seleccion", "pick",
                "cuota_tomada", "casa", "prob_justa", "valor", "stake"]
        nuevo = not os.path.exists(REGISTRO)
        t[cols].to_csv(REGISTRO, mode="a", header=nuevo, index=False)
        print(f"Registrados en {REGISTRO}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fecha = args[0] if args else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5))).date().isoformat()
    try:
        main(fecha, "--registrar" in sys.argv)
    finally:
        A._imprimir_resumen_pedidos()
