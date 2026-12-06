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
from comun import RAIZ, cargar_cierres, cuotas_de, gana, prob_justa  # noqa: E402

REGISTRO = os.path.join(RAIZ, "picks_v2", "registro_picks_v2.csv")


def medir(registro, cierres, partidos):
    goles = partidos.dropna(subset=["fixture_id"]).copy()
    goles["fixture_id"] = goles.fixture_id.astype(int)
    goles = goles.set_index("fixture_id")
    filas = []
    for _, p in registro.iterrows():
        fid = int(p.fixture_id)
        pin = cuotas_de(cierres, fid, "Pinnacle")
        pj = prob_justa(pin, p.mercado, str(p.seleccion)) if pin else np.nan
        clv = p.cuota_tomada * pj - 1 if pd.notna(pj) else np.nan
        res = np.nan
        if fid in goles.index:
            g = goles.loc[fid]
            if g.estado in ("FT", "AET", "PEN"):
                gl = g.goles_90_local if pd.notna(g.get("goles_90_local")) else g.goles_local
                gv = g.goles_90_visitante if pd.notna(g.get("goles_90_visitante")) else g.goles_visitante
                res = (p.cuota_tomada - 1) * p.stake if gana(p.mercado, str(p.seleccion), gl, gv) else -p.stake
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
