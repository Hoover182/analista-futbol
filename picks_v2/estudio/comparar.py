"""Sistema ACTUAL vs NUEVO (recomendaciones del informe) en partidos pasados, 1X2.
Entrena la mezcla modelo+mercado con 26/08-15/10 y compara 16/10-05/12."""
import json, re, numpy as np, pandas as pd
from scipy.optimize import minimize, brentq

R = json.load(open("rondas.json")); C = json.load(open("cierres.json"))
pred = pd.concat([pd.read_csv("pred_ago_nov.csv"), pd.read_csv("pred.csv")])
pred = pred[pred.error.isna() | (pred.error == "")].dropna(subset=["p_local"])
sn = pd.read_pickle("betano_snaps.pkl")
DECISIVO = re.compile(r"final|semi|quarter|round of (16|8)\b|8th|play-?off|knock|leg|quadrangular|1/8|1/4|1/2", re.I)

COPA = re.compile(r"cup|copa|pokal|beker|ta[cç]a|coupe|coppa|trophy|shield|friendl", re.I)

def sin_margen(c):  # metodo power
    inv = np.array(c, float) ** -1
    k = brentq(lambda k: (inv ** k).sum() - 1, 0.5, 3)
    return inv ** k

filas = []
for _, p in pred.iterrows():
    fid = int(p.fixture_id); r = R.get(str(fid))
    if not r or r["estado"] not in ("FT", "AET", "PEN") or None in r["g90"]: continue
    if COPA.search(r["liga"]) or min(p.n_prev_local, p.n_prev_visitante) < 10: continue
    ko = pd.Timestamp(r["fecha"]).tz_convert("UTC")
    s = sn[(sn.fid == fid) & (sn.t_snap < ko - pd.Timedelta(hours=1)) & (sn.t_snap > ko - pd.Timedelta(hours=72))].sort_values("t_snap")
    if s.empty: continue
    e = s.iloc[0]; cuotas = [e.c1, e.cx, e.c2]
    if min(cuotas) <= 1: continue
    gl, gv = r["g90"]; res = 0 if gl > gv else (1 if gl == gv else 2)
    pin = None
    cc = C.get(str(fid), {}).get("casas", {}).get("Pinnacle", {}).get("Match Winner")
    if cc and all(k in cc for k in ("Home", "Draw", "Away")):
        pin = sin_margen([cc["Home"], cc["Draw"], cc["Away"]])
    filas.append(dict(fid=fid, ko=ko, liga=r["liga"], ronda=r["round"], decisivo=bool(DECISIVO.search(r["round"])),
                      pm=np.array([p.p_local, p.p_empate, p.p_visitante]) / 100 if p.p_local > 1 else
                         np.array([p.p_local, p.p_empate, p.p_visitante]),
                      cuotas=np.array(cuotas), pk=sin_margen(cuotas), res=res, pin=pin,
                      horas_antes=(ko - e.t_snap).total_seconds() / 3600))
D = pd.DataFrame(filas)
D["pm"] = D.pm.apply(lambda x: x / x.sum())
tr = D[D.ko < pd.Timestamp("2026-10-16", tz="UTC")]; te = D[D.ko >= pd.Timestamp("2026-10-16", tz="UTC")]
print(f"partidos con modelo + cuota Betano temprana: {len(D)} (entrena {len(tr)}, prueba {len(te)}); "
      f"horas antes del partido (mediana) {D.horas_antes.median():.0f}")

def mezcla(df, a, b):
    z = a * np.log(np.stack(df.pm)) + b * np.log(np.stack(df.pk))
    z = np.exp(z - z.max(1, keepdims=True)); return z / z.sum(1, keepdims=True)
def nll(ab, df):
    P = mezcla(df, *ab); return -np.log(P[np.arange(len(df)), df.res.values]).mean()
ab = minimize(nll, [0.5, 0.5], args=(tr,), method="Nelder-Mead").x
print(f"peso del modelo {ab[0]:.2f} | peso del mercado {ab[1]:.2f}  (Benter: estimado con 26/08-15/10)")

def calidad(P, df):
    y = np.eye(3)[df.res.values]
    return ((P - y) ** 2).sum(1).mean(), -np.log(P[np.arange(len(df)), df.res.values]).mean()
print("\nCalidad de las probabilidades en la prueba (menor = mejor):")
for nom, P in [("modelo solo", np.stack(te.pm)), ("mercado Betano sin margen", np.stack(te.pk)), ("mezcla", mezcla(te, *ab))]:
    b, l = calidad(P, te); print(f"  {nom:28s} Brier {b:.4f}  logloss {l:.4f}")

def apuestas(df, P, regla, una_por_partido):
    out = []
    for i, (_, f) in enumerate(df.iterrows()):
        cands = []
        for k in range(3):
            ev = P[i, k] * f.cuotas[k] - 1
            if regla(P[i, k], f.cuotas[k], ev, f): cands.append((ev, k))
        if una_por_partido and cands: cands = [max(cands)]
        for ev, k in cands:
            gan = f.cuotas[k] - 1 if f.res == k else -1
            clv = f.cuotas[k] * f.pin[k] - 1 if f.pin is not None else np.nan
            out.append(dict(fid=f.fid, ko=f.ko, k=k, cuota=f.cuotas[k], p=P[i, k], ev=ev, gan=gan, clv=clv))
    return pd.DataFrame(out)

def resumen(nom, a):
    if a.empty: print(f"  {nom}: sin apuestas"); return
    a = a.sort_values("ko"); curva = a.gan.cumsum(); dd = (curva.cummax() - curva).max()
    rng = np.random.default_rng(0)
    bs = [rng.choice(a.gan.values, len(a)).mean() for _ in range(2000)]
    lo, hi = np.percentile(bs, [2.5, 97.5]); c = a.clv.dropna()
    print(f"  {nom:52s} {len(a):5d} apuestas | acierto {100*(a.gan>0).mean():4.1f}% | cuota media {a.cuota.mean():.2f} | "
          f"ROI {100*a.gan.mean():+5.1f}% [IC95 {100*lo:+.0f}; {100*hi:+.0f}] | peor caida {dd:.0f} u | "
          f"CLV {('%+.1f%% (n=%d)' % (100*c.mean(), len(c))) if len(c) else 's/d'}")
    return a

Pm, Pb = np.stack(te.pm), mezcla(te, *ab)
print("\nPRUEBA 16/10-05/12, apuesta fija de 1 unidad, cuota de Betano de 1-4 dias antes:")
A = resumen("ACTUAL guion: prob>=60%, cuota>=1,40, valor>0", apuestas(te, Pm, lambda p, c, ev, f: p >= .6 and c >= 1.4 and ev > 0, False))
A2 = resumen("ACTUAL todo lo que el modelo ve con valor", apuestas(te, Pm, lambda p, c, ev, f: ev > 0, False))
resumen("NUEVO paso 1: valor 2-10% (modelo solo)", apuestas(te, Pm, lambda p, c, ev, f: .02 <= ev <= .10, True))
resumen("NUEVO paso 2: + sin partidos decisivos", apuestas(te, Pm, lambda p, c, ev, f: .02 <= ev <= .10 and not f.decisivo, True))
B = resumen("NUEVO completo: mezcla + valor 2-10% + sin decisivos", apuestas(te, Pb, lambda p, c, ev, f: .02 <= ev <= .10 and not f.decisivo, True))

# combinadas de 2 (esta es la mia) con los picks del sistema actual, por dia
if A is not None and len(A) > 1:
    A = A.assign(dia=A.ko.dt.tz_convert("America/Bogota").dt.date)
    comb = []
    for dia, g in A.groupby("dia"):
        g = g.sort_values("p", ascending=False)
        if len(g) >= 2:
            x, y = g.iloc[0], g.iloc[1]
            gana = x.gan > 0 and y.gan > 0
            comb.append(x.cuota * y.cuota - 1 if gana else -1)
    comb = np.array(comb)
    print(f"\n  Combinada diaria de 2 del sistema actual: {len(comb)} combinadas | acierto {100*(comb>0).mean():.0f}% | ROI {100*comb.mean():+.1f}%")

if __name__ == "__main__" and "--ver" in __import__("sys").argv:
    fp = pd.read_csv("fp.csv", encoding="utf-8-sig", low_memory=False).dropna(subset=["fixture_id"])
    fp["fid"] = fp.fixture_id.astype(int); fp = fp.set_index("fid")
    X = te.copy(); X["pm1"] = X.pm.apply(lambda v: v.round(2)); X["pk1"] = X.pk.apply(lambda v: v.round(2))
    X["dif"] = X.apply(lambda f: np.abs(f.pm - f.pk).max(), axis=1)
    print("diferencia media modelo vs mercado:", X.dif.mean().round(3), "| >0.25:", (X.dif > .25).mean().round(3))
    for _, f in X.sort_values("dif", ascending=False).head(12).iterrows():
        r = fp.loc[f.fid]
        print(f.liga[:18], "|", r.equipo_local, "-", r.equipo_visitante, "| modelo", f.pm1, "| Betano", f.pk1, f.cuotas, "| res", f.res, "| h antes", round(f.horas_antes))
