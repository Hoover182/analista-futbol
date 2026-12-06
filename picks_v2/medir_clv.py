"""Mide cada pick registrado contra la cuota de cierre de Pinnacle (CLV).

CLV = cuota_tomada x prob_justa_de_cierre - 1. Positivo en promedio = le
ganamos al mercado: con 50-100 picks ya dice mas que el porcentaje de acierto.
Uso: python picks_v2/medir_clv.py [picks_v2/registro_picks_v2.csv]
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import RAIZ, cargar_cierres, cuotas_de, prob_justa  # noqa: E402
from liquidar import liquidar  # noqa: E402
from referencia import precios_justos  # noqa: E402


def cierre_completo(fid):
    """Precios justos de cierre desde el archivo completo del partido, si existe."""
    import gzip, json
    ruta = os.path.join(RAIZ, "cierres", "completos", f"{fid}.json.gz")
    if not os.path.exists(ruta):
        return None
    with gzip.open(ruta, "rt", encoding="utf-8") as fh:
        f = json.load(fh)
    casas = {}
    for b in f.get("bookmakers", []):
        casas[b["name"]] = {bet["name"]: {str(v["value"]): float(v["odd"]) for v in bet["values"]
                                           if str(v["odd"]).replace(".", "", 1).isdigit()} for bet in b["bets"]}
    return precios_justos(casas)

REGISTRO = os.path.join(RAIZ, "picks_v2", "registro_picks_v2.csv")


def medir(registro, cierres, partidos):
    goles = partidos.dropna(subset=["fixture_id"]).copy()
    goles["fixture_id"] = goles.fixture_id.astype(int)
    goles = goles.set_index("fixture_id")
    filas = []
    for _, p in registro.iterrows():
        fid = int(p.fixture_id)
        completo = cierre_completo(fid)
        if completo is not None:
            pj = completo.get((p.mercado, str(p.seleccion)), (np.nan, None))[0]
        else:
            pin = cuotas_de(cierres, fid, "Pinnacle")
            pj = prob_justa(pin, p.mercado, str(p.seleccion)) if pin else np.nan
        clv = p.cuota_tomada * pj - 1 if pd.notna(pj) else np.nan
        res = np.nan
        if fid in goles.index:
            factor = liquidar(p.mercado, str(p.seleccion), goles.loc[fid].to_dict())
            if factor is not None:
                res = factor * (p.cuota_tomada - 1) * p.stake if factor > 0 else factor * p.stake
        filas.append({**p.to_dict(), "prob_justa_cierre": pj, "clv": clv, "ganancia": res})
    return pd.DataFrame(filas)


def resumen(m):
    c, g = m.clv.dropna(), m.dropna(subset=["ganancia"])
    print(f"Picks: {len(m)} | con cierre de Pinnacle: {len(c)} | terminados: {len(g)}")
    if len(c):
        print(f"CLV medio: {100 * c.mean():+.1f}% | picks con CLV positivo: {100 * (c > 0).mean():.0f}%")
    if len(g):
        print(f"Acierto: {100 * (g.ganancia > 0).mean():.0f}% | ganancia: {g.ganancia.sum():+.2f} u "
              f"sobre {g.stake.sum():.0f} u apostadas (ROI {100 * g.ganancia.sum() / g.stake.sum():+.1f}%)")
    if len(c) < 50:
        print("Ojo: con menos de 50 picks con cierre el CLV todavia es orientativo.")


if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else REGISTRO
    reg = pd.read_csv(ruta)
    partidos = pd.read_csv(os.path.join(RAIZ, "futbol_partidos.csv"), encoding="utf-8-sig", low_memory=False)
    m = medir(reg, cargar_cierres(), partidos)
    pd.set_option("display.width", 220)
    print(m[["fecha_registro", "partido", "mercado", "seleccion", "cuota_tomada", "prob_justa_cierre", "clv", "ganancia"]]
          .round(3).to_string(index=False))
    resumen(m)
