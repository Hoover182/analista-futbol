"""Baja las ultimas cuotas guardadas (~cierre) de api-football para partidos
de los ultimos dias. Guarda 1X2, doble oportunidad y O/U 2.5 de Pinnacle,
Betano, 1xBet y Bet365. Uso: python bajar_cierres.py 2026-11-29 2026-12-05 salida.json"""
import json, os, sys, time, datetime as dt
import requests
KEY = os.environ["APIFOOTBALL_KEY"]
CASAS = {4: "Pinnacle", 32: "Betano", 11: "1xBet", 8: "Bet365"}
APUESTAS = {"Match Winner", "Double Chance", "Goals Over/Under"}
d0, d1 = (dt.date.fromisoformat(x) for x in sys.argv[1:3])
out, pedidos = {}, 0
d = d0
while d <= d1:
    page, total = 1, 1
    while page <= total:
        r = requests.get("https://v3.football.api-sports.io/odds", headers={"x-apisports-key": KEY},
                         params={"date": d.isoformat(), "page": page}, timeout=30).json()
        pedidos += 1
        total = r.get("paging", {}).get("total", 1)
        for f in r.get("response", []):
            casas = {}
            for b in f["bookmakers"]:
                if b["id"] not in CASAS: continue
                casas[CASAS[b["id"]]] = {bet["name"]: {v["value"]: float(v["odd"]) for v in bet["values"]}
                                         for bet in b["bets"] if bet["name"] in APUESTAS}
            if casas:
                out[str(f["fixture"]["id"])] = {"update": f["update"], "fecha": f["fixture"]["date"],
                                                "liga": f["league"]["name"], "casas": casas}
        page += 1
        time.sleep(0.2)
    print(d, "acumulados", len(out), "pedidos", pedidos, flush=True)
    d += dt.timedelta(days=1)
json.dump(out, open(sys.argv[3], "w"), indent=0)
