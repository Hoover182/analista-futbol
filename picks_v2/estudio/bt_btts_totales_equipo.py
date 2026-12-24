"""Backtest pre-registrado (PREREGISTRO_btts_totales_equipo.md): ambos marcan de Pinnacle, A (1X2+total) vs B (+ totales por equipo).
Uso: python picks_v2/estudio/bt_btts_totales_equipo.py <carpeta cierres_extra>  (desde la raiz del repo)"""
import glob, json, os, sys
from collections import defaultdict
import numpy as np, pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, "picks_v2"))
import referencia as R  # noqa: E402

EXTRA = sys.argv[1]
DESDE, HASTA = "2026-12-13", "2026-12-23"


def cargar(patron):
    fs = [f for f in glob.glob(patron) if DESDE <= os.path.basename(f)[:10] <= HASTA]
    return pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)


cron = cargar(os.path.join(RAIZ, "cierres", "*.csv.gz"))
extra = cargar(os.path.join(EXTRA, "*.csv.gz"))
pin = pd.concat([cron[cron.casa == "Pinnacle"], extra[(extra.casa == "Pinnacle") & extra.mercado.isin(["Total - Home", "Total - Away"])]])
bet = pd.concat([cron, extra])
bet = bet[(bet.casa == "Betano") & (bet.mercado == "Both Teams Score")]
res = pd.read_csv(os.path.join(RAIZ, "futbol_partidos.csv"), low_memory=False)
res = res[res.estado.isin(["FT", "AET", "PEN"])].set_index("fixture_id")

filas = []
for fid, g in pin.groupby("fixture_id"):
    if fid not in res.index or not {"Total - Home", "Total - Away"} & set(g.mercado) or "Match Winner" not in set(g.mercado):
        continue
    m = defaultdict(dict)
    for r in g.itertuples():
        m[r.mercado][r.seleccion] = r.cuota
    jp = R.justas_casa(m)
    dA = R.distribucion(jp, "Match Winner", "Goals Over/Under")
    dB = R.distribucion(jp, "Match Winner", "Goals Over/Under", R.TOTALES_EQUIPO)
    if not dA or not dB:
        continue
    pA = sum(p for (a, b), p in dA.items() if a > 0 and b > 0)
    pB = sum(p for (a, b), p in dB.items() if a > 0 and b > 0)
    x = res.loc[fid]
    gl = x.goles_90_local if pd.notna(x.get("goles_90_local")) else x.goles_local
    gv = x.goles_90_visitante if pd.notna(x.get("goles_90_visitante")) else x.goles_visitante
    y = float(gl > 0 and gv > 0)
    b = bet[bet.fixture_id == fid].set_index("seleccion").cuota
    filas.append(dict(fixture_id=fid, liga=g.liga.iloc[0], pA=pA, pB=pB, y=y,
                      betano_si=b.get("Yes", np.nan), betano_no=b.get("No", np.nan)))

t = pd.DataFrame(filas)
t["bA"], t["bB"] = (t.pA - t.y) ** 2, (t.pB - t.y) ** 2
d = (t.bA - t.bB).to_numpy()
rng = np.random.default_rng(2026)
boot = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)])
lo, hi = np.percentile(boot, [5, 95])
ll = lambda p: -(t.y * np.log(p) + (1 - t.y) * np.log(1 - p)).mean()  # noqa: E731
lado = lambda p, s, n: np.where(p * s - 1 > 0.03, "si", np.where((1 - p) * n - 1 > 0.03, "no", ""))  # noqa: E731
cambia = int((lado(t.pA, t.betano_si, t.betano_no) != lado(t.pB, t.betano_si, t.betano_no)).sum())
out = dict(n=len(t), brier_A=t.bA.mean(), brier_B=t.bB.mean(), d_media=d.mean(), ic90=[lo, hi],
           logloss_A=ll(t.pA), logloss_B=ll(t.pB), cambio_medio_abs=(t.pB - t.pA).abs().mean(),
           cambio_max=(t.pB - t.pA).abs().max(), tasa_real=t.y.mean(), pA_media=t.pA.mean(), pB_media=t.pB.mean(),
           cambia_lado_vs_betano_3pct=cambia, con_betano=int(t.betano_si.notna().sum()),
           veredicto="B ENTRA" if d.mean() >= 0 and lo > -0.002 else "B NO ENTRA")
t.to_csv(os.path.join(os.path.dirname(__file__), "bt_btts_totales_equipo_filas.csv"), index=False)
json.dump(out, open(os.path.join(os.path.dirname(__file__), "resultados_btts_totales_equipo.json"), "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float))
