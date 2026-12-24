"""Cuota justa de CUALQUIER seleccion de Betano, en 3 niveles de confianza:

1. "pinnacle": Pinnacle cotiza el mismo mercado y la misma linea -> se le saca
   el margen al grupo (par Over/Under, par de handicap o el mercado entero).
2. "pinnacle_marcador": se deriva de una distribucion de marcadores
   (Dixon-Coles) ajustada al 1X2 y al total de goles de Pinnacle, del partido o
   del primer tiempo: ambos marcan, par/impar, goles exactos, resultado + ambos
   marcan, totales de equipo, etc.
3. "consenso": promedio de las probabilidades sin margen de las demas casas
   que cotizan el mercado completo (sin Betano), si hay 2 o mas. Es la idea de
   Kaunitz et al. (2017). Menos confiable: se le exige mas valor.
"""
import re
from collections import defaultdict

import numpy as np

from comun import sin_margen

NIVEL_VALOR_MIN = {"pinnacle": 0.02, "pinnacle_marcador": 0.03, "consenso": 0.04}
_OU = re.compile(r"^(Over|Under) ([\d.]+)$")
_AH = re.compile(r"^(Home|Away) ([+-]?[\d.]+)$")


def grupos(sels):
    """Parte un mercado {seleccion: cuota} en grupos que suman 1."""
    ks = list(sels)
    if all(_OU.match(k) for k in ks):
        g = defaultdict(dict)
        for k in ks:
            g[_OU.match(k).group(2)][k] = sels[k]
        return [v for v in g.values() if len(v) == 2]
    if all(_AH.match(k) for k in ks):
        g = defaultdict(dict)
        for k in ks:
            # api-football escribe las dos puntas con el handicap del LOCAL:
            # "Home -1.5" va con "Away -1.5" (que es visitante +1.5).
            g[float(_AH.match(k).group(2))][k] = sels[k]
        return [v for v in g.values() if len(v) == 2]
    return [dict(sels)] if len(ks) >= 2 else []


def justas_casa(mercados):
    """{(mercado, seleccion): prob} de una casa, mercado por mercado."""
    out = {}
    for m, sels in mercados.items():
        for g in grupos(sels):
            if min(g.values()) <= 1:
                continue
            for k, p in zip(g, sin_margen(list(g.values()))):
                out[(m, k)] = p
    return out


def _dc(lh, la, rho, n=11):
    from math import exp, factorial
    ph = [exp(-lh) * lh ** i / factorial(i) for i in range(n)]
    pa = [exp(-la) * la ** j / factorial(j) for j in range(n)]
    d = {}
    for i in range(n):
        for j in range(n):
            t = 1.0
            if i == 0 and j == 0: t = 1 - lh * la * rho
            elif i == 0 and j == 1: t = 1 + lh * rho
            elif i == 1 and j == 0: t = 1 + la * rho
            elif i == 1 and j == 1: t = 1 - rho
            d[(i, j)] = ph[i] * pa[j] * max(t, 0)
    s = sum(d.values())
    return {k: v / s for k, v in d.items()}


def distribucion(justas, mercado_1x2, mercado_ou, mercados_equipo=None):
    """Distribucion de marcadores tipo Dixon-Coles AJUSTADA a las lineas
    principales de Pinnacle (1X2 y total de goles sin margen). Mas estable que
    el mercado de resultado exacto, que tiene mucho margen en las colas.
    mercados_equipo=("Total - Home", "Total - Away"): si Pinnacle los cotiza, sus Over x.5 entran
    al ajuste (PREREGISTRO_btts_totales_equipo.md); si con ellos no ajusta, se vuelve a la version sin ellos."""
    h = justas.get((mercado_1x2, "Home")); x = justas.get((mercado_1x2, "Draw"))
    ous = [(float(k[1].split()[1]), p) for k, p in justas.items()
           if k[0] == mercado_ou and k[1].startswith("Over ") and float(k[1].split()[1]) % 1 == 0.5]
    if h is None or x is None or not ous:
        return None
    eqs = [(i, float(k[1].split()[1]), p) for i, m in enumerate(mercados_equipo or ()) for k, p in justas.items()
           if k[0] == m and k[1].startswith("Over ") and float(k[1].split()[1]) % 1 == 0.5]
    if eqs:
        d = _ajustar(h, x, ous, eqs)
        if d:
            return d
    return _ajustar(h, x, ous, [])


def _ajustar(h, x, ous, eqs):
    from scipy.optimize import minimize
    def err(v):
        lh, la, rho = v
        if lh <= 0.05 or la <= 0.05 or abs(rho) > 0.3: return 9
        d = _dc(lh, la, rho)
        e = (sum(p for (a, b), p in d.items() if a > b) - h) ** 2 + (sum(p for (a, b), p in d.items() if a == b) - x) ** 2
        for L, p in ous:
            e += (sum(q for (a, b), q in d.items() if a + b > L) - p) ** 2
        for i, L, p in eqs:
            e += (sum(q for ab, q in d.items() if ab[i] > L) - p) ** 2
        return e
    r = minimize(err, [1.4, 1.1, -0.05], method="Nelder-Mead", options={"xatol": 1e-5, "fatol": 1e-10, "maxiter": 2000})
    return _dc(*r.x) if r.fun < 1e-3 else None


def _prob_evento(dist, f):
    return sum(p for (a, b), p in dist.items() if f(a, b))


def derivadas(dist, primer_tiempo=False):
    """Mercados de Betano que salen de la distribucion de marcadores."""
    if not dist:
        return {}
    E = lambda f: _prob_evento(dist, f)  # noqa: E731
    o = {}
    suf = "First Half" if primer_tiempo else None
    if not primer_tiempo:
        ph, pd_, pa = E(lambda a, b: a > b), E(lambda a, b: a == b), E(lambda a, b: a < b)
        o.update({("Match Winner", "Home"): ph, ("Match Winner", "Draw"): pd_, ("Match Winner", "Away"): pa,
                  ("Double Chance", "Home/Draw"): ph + pd_, ("Double Chance", "Draw/Away"): pd_ + pa,
                  ("Double Chance", "Home/Away"): ph + pa,
                  ("Home/Away", "Home"): ph / (ph + pa), ("Home/Away", "Away"): pa / (ph + pa)})
        y = E(lambda a, b: a > 0 and b > 0)
        o[("Both Teams Score", "Yes")], o[("Both Teams Score", "No")] = y, 1 - y
        odd = E(lambda a, b: (a + b) % 2 == 1)
        o[("Odd/Even", "Odd")], o[("Odd/Even", "Even")] = odd, 1 - odd
        for n in range(7):
            o[("Exact Goals Number", str(n))] = E(lambda a, b, n=n: a + b == n)
        o[("Exact Goals Number", "more 7")] = E(lambda a, b: a + b >= 7)
        for lado, idx in (("Home", 0), ("Away", 1)):
            for n in range(4):
                o[(f"{lado} Team Exact Goals Number", str(n))] = E(lambda a, b, n=n, i=idx: (a, b)[i] == n)
            o[(f"{lado} Team Exact Goals Number", "more 4")] = E(lambda a, b, i=idx: (a, b)[i] >= 4)
        for r, fr in (("Home", lambda a, b: a > b), ("Draw", lambda a, b: a == b), ("Away", lambda a, b: a < b)):
            o[("Results/Both Teams Score", f"{r}/Yes")] = E(lambda a, b, fr=fr: fr(a, b) and a > 0 and b > 0)
            o[("Results/Both Teams Score", f"{r}/No")] = E(lambda a, b, fr=fr: fr(a, b) and not (a > 0 and b > 0))
        for x in np.arange(0.5, 7, 1.0):
            ov = E(lambda a, b, x=x: a + b > x)
            o[("Goals Over/Under", f"Over {x}")], o[("Goals Over/Under", f"Under {x}")] = ov, 1 - ov
            for lado, idx, m in (("Home", 0, "Total - Home"), ("Away", 1, "Total - Away")):
                t = E(lambda a, b, x=x, i=idx: (a, b)[i] > x)
                o[(m, f"Over {x}")], o[(m, f"Under {x}")] = t, 1 - t
    else:
        ph, pd_, pa = E(lambda a, b: a > b), E(lambda a, b: a == b), E(lambda a, b: a < b)
        o.update({("First Half Winner", "Home"): ph, ("First Half Winner", "Draw"): pd_, ("First Half Winner", "Away"): pa,
                  ("Double Chance - First Half", "Home/Draw"): ph + pd_, ("Double Chance - First Half", "Draw/Away"): pd_ + pa,
                  ("Double Chance - First Half", "Home/Away"): ph + pa,
                  ("Draw No Bet (1st Half)", "Home"): ph / (ph + pa), ("Draw No Bet (1st Half)", "Away"): pa / (ph + pa)})
        y = E(lambda a, b: a > 0 and b > 0)
        o[("Both Teams Score - First Half", "Yes")], o[("Both Teams Score - First Half", "No")] = y, 1 - y
        for n in range(4):
            o[("Exact Goals Number - First Half", str(n))] = E(lambda a, b, n=n: a + b == n)
        o[("Exact Goals Number - First Half", "more 4")] = E(lambda a, b: a + b >= 4)
        for x in np.arange(0.5, 4, 1.0):
            ov = E(lambda a, b, x=x: a + b > x)
            o[("Goals Over/Under First Half", f"Over {x}")], o[("Goals Over/Under First Half", f"Under {x}")] = ov, 1 - ov
            for lado, idx in (("Home", 0), ("Away", 1)):
                t = E(lambda a, b, x=x, i=idx: (a, b)[i] > x)
                m = f"{lado} Team Total Goals(1st Half)"
                o[(m, f"Over {x}")], o[(m, f"Under {x}")] = t, 1 - t
    return o


ORDEN = ("pinnacle", "pinnacle_marcador", "consenso")
TOTALES_EQUIPO = None  # B = ("Total - Home", "Total - Away"): NO ENTRO en el pre-registro del 24/12 (Brier 0,2410 vs A 0,2408)


def precios_por_nivel(casas):
    """{(mercado, seleccion): {nivel: prob}} con todos los niveles disponibles."""
    out = defaultdict(dict)
    for key, (p, nivel) in _precios(casas, todos=True):
        out[key][nivel] = p
    return out


def precios_justos(casas):
    """casas: {nombre_casa: {mercado: {seleccion: cuota}}} (todas las del partido).
    Devuelve {(mercado, seleccion): (prob_justa, nivel)} con el mejor nivel."""
    out = {}
    for key, niveles in precios_por_nivel(casas).items():
        n = next(n for n in ORDEN if n in niveles)
        out[key] = (niveles[n], n)
    return out


def _precios(casas, todos=True):
    out = []
    otras = [c for k, c in casas.items() if k != "Betano"]
    cons = defaultdict(list)
    for c in otras:
        for key, p in justas_casa(c).items():
            cons[key].append(p)
    for key, ps in cons.items():
        if len(ps) >= 2:
            out.append((key, (float(np.mean(ps)), "consenso")))
    pin = casas.get("Pinnacle")
    if pin:
        jp = justas_casa(pin)
        for key, p in derivadas(distribucion(jp, "First Half Winner", "Goals Over/Under First Half"), True).items():
            out.append((key, (p, "pinnacle_marcador")))
        for key, p in derivadas(distribucion(jp, "Match Winner", "Goals Over/Under", TOTALES_EQUIPO)).items():
            out.append((key, (p, "pinnacle_marcador")))
        for key, p in jp.items():
            out.append((key, (p, "pinnacle")))
    return out
