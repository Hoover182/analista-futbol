"""Estrategia sin modelo: apostar en Betano cuando paga mas que la cuota justa
de Pinnacle (sin margen), con las ultimas cuotas antes del partido (29/11-05/12)."""
import json, numpy as np, pandas as pd
from scipy.optimize import brentq
C = json.load(open("cierres.json")); R = json.load(open("rondas.json"))
def sin_margen(c):
    inv = np.array(c, float) ** -1
    k = brentq(lambda k: (inv ** k).sum() - 1, 0.5, 3); return inv ** k
MERC = {"Match Winner": ["Home", "Draw", "Away"], "Goals Over/Under": ["Over 2.5", "Under 2.5"]}
def gana(m, sel, gl, gv):
    if m == "Match Winner": return {"Home": gl > gv, "Draw": gl == gv, "Away": gl < gv}[sel]
    return (gl + gv > 2.5) if sel == "Over 2.5" else (gl + gv < 2.5)
filas = []
for fid, v in C.items():
    r = R.get(fid); cs = v["casas"]
    if not r or r["estado"] not in ("FT", "AET", "PEN") or None in r["g90"] or "Pinnacle" not in cs or "Betano" not in cs: continue
    gl, gv = r["g90"]
    for m, sels in MERC.items():
        pin, bet = cs["Pinnacle"].get(m, {}), cs["Betano"].get(m, {})
        if not all(s in pin for s in sels) or not all(s in bet for s in sels): continue
        pj = sin_margen([pin[s] for s in sels])
        for s, p in zip(sels, pj):
            filas.append(dict(fid=fid, merc=m, sel=s, p=p, cuota=bet[s], ev=p * bet[s] - 1, gan=bet[s] - 1 if gana(m, s, gl, gv) else -1))
F = pd.DataFrame(filas)
print("partidos:", F.fid.nunique(), "| selecciones:", len(F), "| margen medio Betano vs Pinnacle justo: %.1f%%" % (-100 * F.ev.mean()))
for u in (0, .02, .04):
    a = F[F.ev > u]
    print(f"Betano paga >{100*u:.0f}% sobre lo justo: {len(a)} apuestas ({100*len(a)/len(F):.1f}% de las opciones) | valor esperado medio {100*a.ev.mean():+.1f}% | ROI real {100*a.gan.mean():+.1f}% | acierto {100*(a.gan>0).mean():.0f}% | cuota media {a.cuota.mean():.2f}")
