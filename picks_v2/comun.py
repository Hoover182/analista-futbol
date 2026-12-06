"""Funciones compartidas del sistema de picks v2 (CLV contra Pinnacle)."""
import glob
import os
import re

import numpy as np
import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Rondas donde el historial engana: finales, vueltas, eliminatorias, playoffs.
DECISIVO = re.compile(r"final|semi|quarter|round of (16|8)\b|8th|play-?off|knock|leg|"
                      r"quadrangular|1/8|1/4|1/2|relegation|promotion", re.I)


def sin_margen(cuotas):
    """Probabilidades justas por el metodo power (mejor que dividir por la suma)."""
    inv = np.asarray(cuotas, float) ** -1
    if inv.sum() <= 1:
        return inv / inv.sum()
    lo, hi = 1.0, 5.0  # biseccion: sum(inv**k) baja con k
    for _ in range(60):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if (inv ** k).sum() > 1 else (lo, k)
    return inv ** ((lo + hi) / 2)


def justas(cuotas_casa, mercado):
    """{seleccion: prob justa} para un mercado de una casa (dict seleccion->cuota)."""
    c = cuotas_casa
    if mercado == "Match Winner":
        return _justas_1x2(c)
    if mercado == "Goals Over/Under":
        out = {}
        for s in c:
            if s.startswith("Over "):
                u = "Under " + s[5:]
                if u in c:
                    po, pu = sin_margen([c[s], c[u]])
                    out[s], out[u] = po, pu
        return out
    if len(c) == 2:
        ks = list(c)
        p = sin_margen([c[k] for k in ks])
        return dict(zip(ks, p))
    return None


def _justas_1x2(c):
    if not all(k in c for k in ("Home", "Draw", "Away")):
        return None
    h, d, a = sin_margen([c["Home"], c["Draw"], c["Away"]])
    return {"Home": h, "Draw": d, "Away": a,
            "Home/Draw": h + d, "Draw/Away": d + a, "Home/Away": h + a}


def prob_justa(cuotas_por_mercado, mercado, seleccion):
    """Prob justa de Pinnacle; doble oportunidad se arma desde el 1X2."""
    base_merc = "Match Winner" if mercado in ("Match Winner", "Double Chance") else mercado
    c = cuotas_por_mercado.get(base_merc)
    if not c:
        return np.nan
    j = justas(c, base_merc)
    return np.nan if not j else j.get(seleccion, np.nan)


def gana(mercado, seleccion, gl, gv):
    if mercado == "Match Winner":
        return {"Home": gl > gv, "Draw": gl == gv, "Away": gl < gv}[seleccion]
    if mercado == "Double Chance":
        return {"Home/Draw": gl >= gv, "Draw/Away": gl <= gv, "Home/Away": gl != gv}[seleccion]
    if mercado == "Goals Over/Under":
        lado, linea = seleccion.split()
        return (gl + gv > float(linea)) if lado == "Over" else (gl + gv < float(linea))
    if mercado == "Both Teams Score":
        return (gl > 0 and gv > 0) == (seleccion == "Yes")
    raise ValueError(mercado)


def cargar_cierres():
    archivos = glob.glob(os.path.join(RAIZ, "cierres", "*.csv.gz"))
    if not archivos:
        return pd.DataFrame(columns=["fixture_id", "casa", "mercado", "seleccion", "cuota"])
    return pd.concat([pd.read_csv(a) for a in archivos], ignore_index=True)


def cuotas_de(df, fixture_id, casa):
    x = df[(df.fixture_id == fixture_id) & (df.casa == casa)]
    out = {}
    for _, r in x.iterrows():
        out.setdefault(r.mercado, {})[str(r.seleccion)] = float(r.cuota)
    return out
