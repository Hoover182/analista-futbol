"""Avisa por Telegram cuando al plan de api-football le quedan pocos dias.

Avisa a los 10, 7, 5, 3, 2 y 1 dias, el ultimo dia, y todos los dias si ya vencio.
La fecha sale de /status, no esta escrita en el codigo. Se prueba con --dias N.
"""
import argparse
import math
import os
import sys
from datetime import datetime, timezone

import requests

DIAS_AVISO = {10, 7, 5, 3, 2, 1, 0}


def dias_restantes(fin, ahora):
    return math.floor((fin - ahora).total_seconds() / 86400)


def mensaje(fin, ahora, activo=True):
    d = dias_restantes(fin, ahora)
    cuando = fin.astimezone(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    if not activo or d < 0:
        return f"[analista] El plan de api-football VENCIO ({cuando}). Sin datos ni cuotas hasta renovarlo (USD 19, a mano)."
    if d not in DIAS_AVISO:
        return None
    falta = "menos de un dia" if d == 0 else "1 dia" if d == 1 else f"{d} dias"
    return f"[analista] El plan de api-football vence en {falta}: {cuando}. Hay que renovarlo a mano (USD 19)."


def enviar(texto):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat:
        return "faltan los secretos de Telegram"
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=30,
                          json={"chat_id": chat, "text": texto})
        return None if r.status_code == 200 else f"Telegram respondio HTTP {r.status_code}"
    except requests.RequestException as e:
        return f"error de red ({type(e).__name__})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dias", type=int, help="solo prueba: simula que faltan N dias")
    a = ap.parse_args()
    try:
        r = requests.get("https://v3.football.api-sports.io/status", timeout=30,
                         headers={"x-apisports-key": os.environ.get("APIFOOTBALL_KEY", "")})
        s = r.json()["response"]["subscription"]
        fin = datetime.fromisoformat(s["end"])
    except Exception as e:
        print(f"::error::No se pudo leer el vencimiento ({type(e).__name__})")
        return 1
    ahora = datetime.now(timezone.utc)
    if a.dias is not None:
        ahora = datetime.fromtimestamp(fin.timestamp() - a.dias * 86400 - 60, timezone.utc)
    texto = mensaje(fin, ahora, bool(s.get("active")))
    print("dias restantes:", dias_restantes(fin, ahora), "| aviso:", "si" if texto else "no")
    if not texto:
        return 0
    error = enviar(("PRUEBA. " if a.dias is not None else "") + texto)
    if error:
        print(f"::error::{error}")
        return 1
    print("enviado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
