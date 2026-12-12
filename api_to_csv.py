import json
import os
import re
import time
import requests
import pandas as pd
from datetime import datetime, timedelta

from data_loader import LIGAS_VALIDAS

API_KEY  = os.environ.get("APIFOOTBALL_KEY", "")
BASE_URL = "https://v3.football.api-sports.io"

ESTADOS_GUARDAR = {"FT", "AET", "PEN", "NS", "1H", "HT", "2H", "ET", "SUSP"}

LIGAS = [
    {"liga": "Premier League",             "id": 39,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "La Liga",                    "id": 140, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Serie A",                    "id": 135, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Bundesliga",                 "id": 78,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Ligue 1",                    "id": 61,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Primeira Liga",              "id": 94,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Eredivisie",                 "id": 88,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Pro League Belgica",         "id": 144, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Super Lig Turquia",          "id": 203, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Champions League",           "id": 2,   "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Europa League",              "id": 3,   "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Conference League",          "id": 848, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "FA Cup",                     "id": 45,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Copa del Rey",               "id": 143, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Coppa Italia",               "id": 137, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "DFB Pokal",                  "id": 81,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Coupe de France",            "id": 66,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Taça de Portugal",           "id": 96,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "KNVB Beker",                 "id": 90,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Copa Belgica",               "id": 146, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Turkiye Kupasi",             "id": 206, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Premier League Egipto",      "id": 233, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Copa Egipto",                "id": 714, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Pro League Arabia",          "id": 307, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "MLS",                        "id": 253, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Liga MX",                    "id": 262, "temporada": None, "inicio": "2026-01-01"},
    {"liga": "Liga Profesional Argentina", "id": 128, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Brasileirao",                "id": 71,  "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Liga Colombia",              "id": 239, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Primera Division Chile",     "id": 265, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Primera Division Uruguay",   "id": 268, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Primera Division Peru",      "id": 281, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Liga Pro Ecuador",           "id": 242, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Primera Division Venezuela", "id": 299, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Primera Division Bolivia",   "id": 344, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Division Profesional Paraguay","id": 250,"temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa Libertadores",          "id": 13,  "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa Sudamericana",          "id": 11,  "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Recopa Sudamericana",        "id": 541, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa Argentina",             "id": 130, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa do Brasil",             "id": 73,  "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa Chile",                 "id": 267, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa Colombia",              "id": 241, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa Uruguay",               "id": 270, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Mundial 2026",                "id": 1,   "temporada": 2026, "inicio": "2026-06-01"},
    # Supercopas de las 5 grandes ligas europeas. La API devuelve el mismo
    # nombre generico "Super Cup" para Italia (547), Espana (556) y Alemania
    # (529) -- mismo patron de colision que Serie A/Primera Division, ya
    # verificado en vivo (confirmo 12 filas historicas mezcladas bajo ese
    # nombre generico). Community Shield (528) y Trophee des Champions (526)
    # son unicos en la API, sin sufijo necesario.
    {"liga": "Community Shield",           "id": 528, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Trophée des Champions",      "id": 526, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Super Cup Italia",           "id": 547, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Super Cup Espana",           "id": 556, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Super Cup Alemania",         "id": 529, "temporada": None, "inicio": "2025-08-01"},
    # 18 competencias nuevas confirmadas id por id contra la API en vivo
    # (ver conversacion de diseno) para completar paises con cobertura
    # parcial. Excluidos a proposito de esta tanda: "Primera B"/"Segunda
    # Division" genericas (Colombia/Chile/Mexico/Uruguay) y 5 casos sin
    # confirmar (Primera/Segunda Federacion Espana, National Francia,
    # Liga Premier Mexico, Copa de la Liga Profesional Argentina) --
    # quedan para otra sesion. Sufijo de pais donde la API devuelve un
    # nombre generico ("Super Cup", "Superliga") que ya colisiona o podria
    # colisionar con otro pais, mismo criterio que las supercopas de
    # arriba.
    {"liga": "EFL Cup Inglaterra",                    "id": 48,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Liga 3 Portugal",                       "id": 865, "temporada": None, "inicio": "2025-08-01"},
    # Taça da Liga y 2. Lig Turquia: la API todavia no creo la edicion
    # "2026" de estas 2 competencias puntuales (confirmado en vivo -- season=2026
    # devuelve 0 partidos, season=2025 devuelve los partidos reales de la
    # edicion en curso). temporada=None igual, mismo criterio que el resto
    # de ligas agosto-mayo -- se autocorrige solo apenas la API cree la
    # edicion 2026, sin tocar este archivo de nuevo.
    {"liga": "Taça da Liga Portugal",                 "id": 97,  "temporada": None, "inicio": "2025-08-01"},
    {"liga": "2. Lig Turquia",                        "id": 205, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Super Cup Turquia",                     "id": 551, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Division 1 Arabia Saudita",             "id": 308, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "King Cup Arabia Saudita",                "id": 504, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Super Cup Arabia Saudita",              "id": 826, "temporada": None, "inicio": "2025-08-01"},
    {"liga": "Liga de Expansion MX",                  "id": 263, "temporada": None, "inicio": "2026-01-01"},
    {"liga": "Primera Nacional Argentina",            "id": 129, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Primera C Argentina",                   "id": 132, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Serie D Brasil",                        "id": 76,  "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Supercopa do Brasil",                   "id": 632, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Superliga Colombia",                    "id": 713, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Super Cup Chile",                       "id": 527, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Super Copa Uruguay",                    "id": 842, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Copa de la Division Profesional Bolivia","id": 964, "temporada": 2026, "inicio": "2026-01-01"},
    {"liga": "Supercopa de Ecuador",                  "id": 853, "temporada": 2026, "inicio": "2026-01-01"},
]

CSV_SALIDA = "futbol_partidos.csv"

# Cache de team_id de api-football (equipo -> id) persistido a disco entre
# corridas del cron -- el id de un equipo no cambia de un dia a otro, asi
# que sin esto actualizar_h2h_desactualizado() volvia a resolver ~500
# equipos de nivel 1 desde cero TODOS los dias via buscar_team_id() (hasta
# varios requests por equipo cuando el primer intento de busqueda no da
# con el pais esperado). Medido en vivo: era el mayor gasto de cuota del
# cron diario. Mismo directorio que CSV_SALIDA -- si el CSV persiste
# entre corridas del cron (crece dia a dia sin re-descarga completa), este
# archivo tambien deberia.
CACHE_TEAM_IDS_PATH = "cache_team_ids.json"

# Ver backfillear_equipos_desconocidos_internacionales() -- misma logica
# de union con LIGAS_VALIDAS que ya usa data_loader.filtrar_ligas_validas(),
# duplicada aqui a proposito (lado de ESCRITURA, data_loader.py es el
# lado de LECTURA, mismo patron que CACHE_TEAM_IDS_PATH/cache_team_id).
LIGAS_AUTO_DETECTADAS_PATH = "ligas_auto_detectadas.json"

# Las 5 copas de clubes internacionales donde aparecen equipos de ligas
# que nunca trackeamos (ej. Bodo/Glimt de Noruega en Champions League).
# No incluye Recopa Sudamericana a proposito -- pedido explicito del
# usuario, alcance mas acotado que LIGAS_INTL_CLUB del script de auditoria
# de sesgo de Elo (auditar_sesgo_liga_elo.py), que es un proposito distinto.
LIGAS_INTL_FOCUS_DESCONOCIDOS = [
    "Champions League", "Europa League", "Conference League",
    "Copa Libertadores", "Copa Sudamericana",
]

# Fragmentos (en minuscula) que descartan un partido del backfill de
# equipos desconocidos aunque venga de un fixture real del equipo -- no
# queremos ensuciar su historial con amistosos/juveniles/reserva, que
# infladan mal las medias del modelo.
PALABRAS_NO_COMPETITIVAS = (
    "friendlies", "u17", "u18", "u19", "u20", "u21", "u23",
    "reserve", "women", "academy",
)

# Equipos desconocidos en copas internacionales (2026-10-10). Antes: 8
# equipos y 150 pedidos por corrida, ultimos 15 partidos, y solo equipos con
# menos de 10 filas en total. Medido: de 72 desconocidos con partido
# internacional desde el 27/08, 53 tenian menos de 10 partidos -- 49 nunca
# se procesaron (el 27/08 jugaron 56 el mismo dia) y los que llegaban a 10
# no se volvian a actualizar.
N_EQUIPOS_DESCONOCIDOS_MAX = 60
LIMITE_LLAMADAS_EQUIPOS_DESCONOCIDOS = 700
# Se piden mas partidos de los que se guardan: entre los ultimos vienen
# amistosos, juveniles y partidos sin terminar, que se descartan.
PARTIDOS_A_PEDIR_EQUIPO_DESCONOCIDO = 20
PARTIDOS_OFICIALES_EQUIPO_DESCONOCIDO = 10
# Maximo de pedidos que puede costar un equipo: 1 de partidos + 2 por
# partido nuevo (construir_fila pide estadisticas y eventos; medido con la
# API real el 2026-10-10: 34 filas = 68 pedidos). No se empieza un equipo
# sin ese presupuesto, para no dejarlo a medias.
PEDIDOS_MAX_POR_EQUIPO_DESCONOCIDO = 1 + 2 * PARTIDOS_OFICIALES_EQUIPO_DESCONOCIDO

# team_id de cada equipo tal como vino en los partidos descargados en ESTA
# corrida (registrar_team_ids_de_fixtures). Es el id exacto del equipo que
# juega ese partido; el paso de equipos desconocidos lo usa en vez de buscar
# por nombre.
_IDS_DE_PARTIDOS = {}


def _cargar_cache_team_ids():
    import json
    import os
    if not os.path.exists(CACHE_TEAM_IDS_PATH):
        return {}
    try:
        with open(CACHE_TEAM_IDS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def registrar_team_ids_de_fixtures(fixtures, cache_team_id):
    """Guarda en el cache el team_id que la API ya trae en cada partido
    descargado (teams.home.id / teams.away.id), con el mismo nombre
    normalizado que usa construir_fila(). Es el id exacto del equipo que
    juega ese partido, sin buscar por nombre y sin gastar pedidos. Nunca
    pisa un id que ya estaba: si no coincide, lo devuelve como conflicto
    para que quede en el log. Devuelve (nuevos, conflictos)."""
    nuevos, conflictos = 0, {}
    for f in fixtures:
        for lado in ("home", "away"):
            equipo = (f.get("teams") or {}).get(lado) or {}
            nombre = normalizar_nombre_equipo(equipo.get("name") or "")
            tid = equipo.get("id")
            if not nombre or not tid:
                continue
            _IDS_DE_PARTIDOS[nombre] = tid
            fixture_id = (f.get("fixture") or {}).get("id")
            if fixture_id is not None:
                _IDS_POR_FIXTURE.setdefault(int(fixture_id), {})[nombre] = tid
            actual = cache_team_id.get(nombre)
            if actual is None:
                cache_team_id[nombre] = tid
                nuevos += 1
            elif actual != tid:
                conflictos[nombre] = (actual, tid)
    return nuevos, conflictos


# team_id de los DOS equipos de cada partido descargado en esta corrida, por
# fixture_id: {fixture_id: {nombre: team_id}}. A diferencia de
# _IDS_DE_PARTIDOS (por nombre), no se confunde si dos clubes distintos
# comparten nombre: es el id de quien juega ESE partido.
_IDS_POR_FIXTURE = {}


def ids_de_partidos_proximos(df, ahora):
    """{equipo: team_id} de los partidos NS de la ventana de H2H (ahora ..
    ahora + DIAS_VENTANA_H2H), tomado de _IDS_POR_FIXTURE. Si en la ventana
    un mismo nombre aparece con dos ids distintos (homonimos), se omite: no
    hay forma segura de saber a cual corresponde el cache."""
    fecha_dt = pd.to_datetime(df["fecha"], errors="coerce", utc=True)
    proximos = df[(df["estado"] == "NS") & (fecha_dt >= ahora) & (fecha_dt <= ahora + timedelta(days=DIAS_VENTANA_H2H))]
    ids, ambiguos = {}, set()
    for fid, local, visitante in zip(proximos["fixture_id"], proximos["equipo_local"], proximos["equipo_visitante"]):
        try:
            del_partido = _IDS_POR_FIXTURE.get(int(fid)) or {}
        except (TypeError, ValueError):
            continue
        for equipo in (local, visitante):
            tid = del_partido.get(equipo)
            if not tid:
                continue
            if equipo in ids and ids[equipo] != tid:
                ambiguos.add(equipo)
            ids[equipo] = tid
    return {e: t for e, t in ids.items() if e not in ambiguos}


def corregir_cache_con_partidos(cache_team_id, ids_proximos):
    """Pone en el cache el id del partido cuando el guardado es otro o
    falta. Devuelve {equipo: (id_anterior, id_del_partido)} solo de los que
    TENIAN otro id (los corregidos)."""
    corregidos = {}
    for equipo, tid in ids_proximos.items():
        anterior = cache_team_id.get(equipo)
        if anterior is not None and anterior != tid:
            corregidos[equipo] = (anterior, tid)
        cache_team_id[equipo] = tid
    return corregidos


def destrabar_pares(consultados, equipos):
    """Saca de la memoria de pares consultados los de esos equipos: se
    habian consultado con el id de otro club. Devuelve cuantos saco."""
    claves = [k for k in consultados if set(k.split(" | ")) & set(equipos)]
    for k in claves:
        del consultados[k]
    return len(claves)


def _guardar_cache_team_ids(cache):
    import json
    # Solo se persisten resoluciones EXITOSAS (id no nulo). Un equipo que
    # no se pudo resolver en esta corrida (podria ser un fallo transitorio
    # de la API, no que el equipo no exista) no debe quedar bloqueado para
    # siempre -- la proxima corrida lo reintenta.
    limpio = {nombre: tid for nombre, tid in cache.items() if tid is not None}
    with open(CACHE_TEAM_IDS_PATH, "w", encoding="utf-8") as f:
        json.dump(limpio, f, ensure_ascii=False, indent=2)


# Contador de pedidos a api-football por paso del cron. Antes el consumo
# real por paso no se media: solo se sabia el total del dia (/status).
# Medido el 2026-09-26 con el CSV de ese dia: el paso de H2H pedia 3000
# pares por corrida (tope) de 3740 seleccionados, y 2848 ya tenian sus 5
# cruces -- ~3000 pedidos para 5 filas nuevas. Ver actualizar_h2h_desactualizado().
_PEDIDOS = {"paso": "sin paso", "por_paso": {}, "restantes_dia": None}


def _paso(nombre):
    _PEDIDOS["paso"] = nombre


INTERVALO_MIN_S = 0.25
ESPERAS_429 = (15, 30, 60)


def _es_429(resp):
    if getattr(resp, "status_code", None) == 429:
        return True
    try:
        errores = resp.json().get("errors")
    except Exception:
        return False
    return isinstance(errores, dict) and "rateLimit" in errores


def _get_api(url, **kwargs):
    """requests.get para api-football que cuenta el pedido en el paso actual
    y guarda cuantos quedan en el dia (header x-ratelimit-requests-remaining,
    confirmado en vivo el 2026-09-26).

    01/12/2026: no pasa de ~240 pedidos por minuto (el plan Pro corta en 300)
    y reintenta los 429 (por status o por errors.rateLimit). En GitHub Actions
    el cron corrio tan rapido que 429 dejo vacias stats ya guardadas."""
    for intento, espera in enumerate(ESPERAS_429 + (None,)):
        falta = _PEDIDOS.get("ultimo", 0.0) + INTERVALO_MIN_S - time.monotonic()
        if falta > 0:
            time.sleep(falta)
        _PEDIDOS["ultimo"] = time.monotonic()
        resp = requests.get(url, **kwargs)
        paso = _PEDIDOS["paso"]
        _PEDIDOS["por_paso"][paso] = _PEDIDOS["por_paso"].get(paso, 0) + 1
        if espera is None or not _es_429(resp):
            break
        print(f"  429 de api-football: espera {espera} s (reintento {intento + 1})")
        time.sleep(espera)
    restantes = getattr(resp, "headers", {}).get("x-ratelimit-requests-remaining")
    if restantes is not None:
        _PEDIDOS["restantes_dia"] = restantes
    return resp


def _imprimir_resumen_pedidos():
    total = sum(_PEDIDOS["por_paso"].values())
    print(f"\n=== Pedidos a api-football en esta corrida: {total} "
          f"(quedan en el dia: {_PEDIDOS['restantes_dia'] or 'desconocido'}) ===")
    for paso, n in _PEDIDOS["por_paso"].items():
        print(f"  {paso}: {n}")


def api_get(endpoint, params=None):
    headers = {"x-apisports-key": API_KEY}
    url = f"{BASE_URL}/{endpoint}"
    try:
        response = _get_api(url, headers=headers, params=params, timeout=30)
        if response.status_code == 200:
            return response.json()
        print(f"  Error API {response.status_code} en {endpoint}")
        return {}
    except requests.exceptions.Timeout:
        print(f"  Timeout en {endpoint}")
        return {}
    except requests.exceptions.ConnectionError:
        print(f"  Error de conexion en {endpoint}")
        return {}
    except Exception as e:
        print(f"  Error inesperado en {endpoint}: {e}")
        return {}


def _safe_int(valor):
    try:
        if valor is None or valor == "None":
            return 0
        return int(valor)
    except (TypeError, ValueError):
        return 0


def _goles_90(fixture):
    """Marcador a 90' (score.fulltime de api-football), sin prorroga ni
    tanda. Verificado en vivo: en AET goals = fulltime + extratime; en PEN
    goals = fulltime (+ extratime) y la tanda va aparte en score.penalty.
    Se lee fulltime directo (extratime viene null si no hubo goles).
    Devuelve (None, None) si la API no lo trae -- nunca 0, a diferencia
    de _safe_int -- para no falsear partidos no terminados."""
    ft = (fixture.get("score") or {}).get("fulltime") or {}
    h, a = ft.get("home"), ft.get("away")
    if h is None or a is None:
        return None, None
    return int(h), int(a)


def _safe_float(valor):
    try:
        if valor is None or valor == "None":
            return None
        return float(valor)
    except (TypeError, ValueError):
        return None


def obtener_estadisticas_partido(fixture_id):
    data = api_get("fixtures/statistics", params={"fixture": fixture_id})
    return data.get("response", [])


# Estadisticas de estilo de juego (pases, tiros por zona, fueras de juego).
# Vienen en la MISMA respuesta de /fixtures/statistics que ya se pide para
# corners y tiros: no cuestan pedidos extra. Las columnas ya existian en el
# CSV (solo llenas en 79 partidos del Mundial) con este significado,
# verificado contra esas filas: tiros_fuera = "Shots off Goal" (afuera del
# arco, NO afuera del area), tiros_dentro = "Shots insidebox".
ESTADISTICAS_ESTILO = {
    "Total passes":    "pases_total",
    "Passes accurate": "pases_precisos",
    "Shots insidebox": "tiros_dentro",
    "Shots off Goal":  "tiros_fuera",
    "Blocked Shots":   "tiros_bloqueados",
    "Offsides":        "fuera_juego",
}
COLUMNAS_ESTILO = [f"{c}_{lado}" for c in ESTADISTICAS_ESTILO.values()
                   for lado in ("local", "visitante")]
COLUMNAS_PARTIDO_ESTILO = ["formacion_local", "formacion_visitante",
                           "minutos_goles_local", "minutos_goles_visitante"]


def extraer_estadisticas_estilo(stats, local):
    """Columnas de estilo desde la respuesta de /fixtures/statistics.
    None (nunca 0) si la API no trae el dato, igual que corners o tiros."""
    fila = {c: None for c in COLUMNAS_ESTILO}
    for equipo_stats in stats or []:
        nombre = normalizar_nombre_equipo(equipo_stats.get("team", {}).get("name", ""))
        lado = "local" if nombre == local else "visitante"
        for stat in equipo_stats.get("statistics", []):
            col = ESTADISTICAS_ESTILO.get(stat.get("type", ""))
            if col and stat.get("value") is not None:
                fila[f"{col}_{lado}"] = _safe_int(stat.get("value"))
    return fila


def extraer_formaciones(lineups, local):
    """Formacion titular de cada equipo ("4-2-3-1") desde /fixtures/lineups."""
    fila = {"formacion_local": None, "formacion_visitante": None}
    for equipo in lineups or []:
        nombre = normalizar_nombre_equipo(equipo.get("team", {}).get("name", ""))
        lado = "local" if nombre == local else "visitante"
        fila[f"formacion_{lado}"] = equipo.get("formation") or None
    return fila


def obtener_formaciones(fixture_id, local):
    data = api_get("fixtures/lineups", params={"fixture": fixture_id})
    return extraer_formaciones(data.get("response", []), local)


def obtener_datos_mitad(fixture_id, local, visitante):
    """Descarga eventos del partido y calcula goles/tarjetas por mitad."""
    data = api_get("fixtures/events", params={"fixture": fixture_id})
    return calcular_datos_mitad(data.get("response", []), local)


def calcular_datos_mitad(eventos, local):
    """Goles/tarjetas por mitad y minutos de gol desde la lista de eventos
    (la de /fixtures/events o la que trae /fixtures?ids=)."""
    gl_1t = gl_2t = gv_1t = gv_2t = 0
    tl_1t = tl_2t = tv_1t = tv_2t = 0
    # Minuto de cada gol ("23;67;90"), por equipo. 45+2 se guarda como 45 y
    # 90+3 como 90 (minuto "elapsed" de la API); prorroga = 91-120.
    min_l, min_v = [], []
    
    for evento in eventos:
        minuto = evento.get("time", {}).get("elapsed", 0) or 0
        extra_min = evento.get("time", {}).get("extra", 0) or 0
        tipo = evento.get("type", "")
        detalle = evento.get("detail", "")
        equipo = evento.get("team", {}).get("name", "")
        jugador = evento.get("player", {}).get("name", None)
        es_local = equipo == local
        
        if minuto >= 120 and extra_min > 0:
            continue
        es_1t = minuto <= 45
        
        if tipo == "Goal":
            if "Cancelled" in detalle or "Disallowed" in detalle:
                continue
            if jugador is None or jugador == "None":
                continue
            if detalle in ["Normal Goal", "Penalty", "Own Goal"]:
                if es_local:
                    if es_1t: gl_1t += 1
                    else: gl_2t += 1
                    min_l.append(minuto)
                else:
                    if es_1t: gv_1t += 1
                    else: gv_2t += 1
                    min_v.append(minuto)
        elif tipo == "Card" and "Yellow" in detalle:
            if es_local:
                if es_1t: tl_1t += 1
                else: tl_2t += 1
            else:
                if es_1t: tv_1t += 1
                else: tv_2t += 1
    
    return {
        "goles_local_1t": gl_1t, "goles_local_2t": gl_2t,
        "goles_visitante_1t": gv_1t, "goles_visitante_2t": gv_2t,
        "tarjetas_local_1t": tl_1t, "tarjetas_local_2t": tl_2t,
        "tarjetas_visitante_1t": tv_1t, "tarjetas_visitante_2t": tv_2t,
        "minutos_goles_local": ";".join(str(m) for m in sorted(min_l)),
        "minutos_goles_visitante": ";".join(str(m) for m in sorted(min_v)),
    }


NOMBRES_EQUIPO_NORMALIZADOS = {
    "1. FC Heidenheim": "FC Heidenheim",
    "Borussia Monchengladbach": "Borussia Mönchengladbach",
    "Vfl Bochum": "VfL Bochum",
    "Al Masry": "AL Masry",
    "como": "Como",
    "Fortuna Dusseldorf": "Fortuna Düsseldorf",
}


def normalizar_nombre_equipo(nombre):
    """Fuerza siempre la misma forma canonica para equipos donde la API
    devuelve nombres inconsistentes entre consultas (con/sin numero inicial,
    con/sin caracteres especiales, mayusculas distintas)."""
    return NOMBRES_EQUIPO_NORMALIZADOS.get(nombre, nombre)


MAPEO_LIGAS_H2H = {
    "S" + chr(252) + "per Lig": "Super Lig Turquia",
    "Jupiler Pro League":            "Pro League Belgica",
    "Copa de la Liga Profesional":   "Liga Profesional Argentina",
}

# La API devuelve el mismo "name" para ligas de paises distintos (ej. Brasil
# e Italia comparten literalmente "Serie A", distinguibles solo por id/country
# -- verificado en vivo: id=71/country=Brazil vs id=135/country=Italy). Mapear
# por nombre en normalizar_liga_h2h() etiquetaba mal cualquier partido de H2H
# de la liga contaminante. ID_A_LIGA usa el id real (unico por competencia,
# a diferencia del nombre) como fuente de verdad, construido desde la misma
# lista LIGAS que ya usa la descarga regular de fixtures -- no un mapeo
# nuevo por separado.
ID_A_LIGA = {comp["id"]: comp["liga"] for comp in LIGAS}

# Mismo problema que Serie A/Brasileirao arriba, pero para una liga que
# NUNCA fue nivel 1 (no esta en LIGAS -- no se descarga como competencia
# completa, solo aparece de rebote via H2H de equipos rastreados que
# jugaron ahi). Sin esto, normalizar_liga_h2h() caia al mapeo por
# nombre (que tampoco tenia "Serie B"), dejando el nombre crudo sin
# distinguir pais -- confirmado en vivo, 37 partidos de Brasil e Italia
# mezclados bajo "Serie B" a secas. Verificado en vivo: id=72/country=
# Brazil vs id=136/country=Italy comparten literalmente "Serie B".
ID_A_LIGA.update({
    72: "Serie B Brasil",
    136: "Serie B Italia",
    # Segunda Division de Espana (Spain, id 141): los cruces de H2H de esa
    # liga quedaban con el nombre crudo "Segunda División", que el backend
    # descartaba -- caso Malaga-Espanyol (2026-10-09): el cruce de 2021 no
    # aparecia y la nota decia "hace 8 anos" por el de 2018.
    141: "Segunda Division Espana",
})


LIGAS_NIVEL_1 = [
    "Premier League", "La Liga", "Serie A", "Bundesliga", "Ligue 1", "Primeira Liga",
    "Eredivisie", "Pro League Belgica", "Premier League Egipto", "Pro League Arabia",
    "Super Lig Turquia", "Liga Profesional Argentina", "Brasileirao", "Liga Colombia",
    "Primera Division Chile", "Primera Division Uruguay", "Primera Division Peru",
    "Liga Pro Ecuador", "Primera Division Venezuela", "Primera Division Bolivia",
    "Division Profesional Paraguay", "Liga MX", "MLS",
]

# Pais que devuelve la API (campo "country") para cada liga nivel 1. Se usa
# para desambiguar equipos con nombres genericos que existen en varios
# paises (Platense, Nacional, Cerro, etc), donde buscar_team_id() podia
# devolver el equipo equivocado por tomar ciegamente el primer resultado.
LIGA_A_PAIS = {
    "Premier League":                "England",
    "La Liga":                       "Spain",
    "Serie A":                       "Italy",
    "Bundesliga":                    "Germany",
    "Ligue 1":                       "France",
    "Primeira Liga":                 "Portugal",
    "Eredivisie":                    "Netherlands",
    "Pro League Belgica":            "Belgium",
    "Premier League Egipto":         "Egypt",
    "Pro League Arabia":             "Saudi-Arabia",
    "Super Lig Turquia":             "Turkey",
    "Liga Profesional Argentina":    "Argentina",
    "Brasileirao":                   "Brazil",
    "Liga Colombia":                 "Colombia",
    "Primera Division Chile":        "Chile",
    "Primera Division Uruguay":      "Uruguay",
    "Primera Division Peru":         "Peru",
    "Liga Pro Ecuador":              "Ecuador",
    "Primera Division Venezuela":    "Venezuela",
    "Primera Division Bolivia":      "Bolivia",
    "Division Profesional Paraguay": "Paraguay",
    "Liga MX":                       "Mexico",
    "MLS":                           "USA",
}


def construir_pais_esperado_por_equipo(df):
    """Pais esperado de cada equipo nivel 1, segun en que liga(s) nivel 1 jugo
    dentro del CSV. Un equipo puede tener mas de un pais esperado si el nombre
    se repite sin querer entre dos ligas (caso raro); en ese caso no se filtra
    por pais para evitar descartar el candidato correcto.
    Extraido de actualizar_h2h_desactualizado() para poder reutilizarlo desde
    otros scripts (ej. descarga de jugadores) sin duplicar la logica."""
    import pandas as pd

    pais_esperado_por_equipo = {}
    for liga in LIGAS_NIVEL_1:
        pais = LIGA_A_PAIS.get(liga)
        if not pais:
            continue
        sub = df[df["liga"] == liga]
        for nombre in pd.concat([sub["equipo_local"], sub["equipo_visitante"]]).dropna().unique():
            pais_esperado_por_equipo.setdefault(nombre, set()).add(pais)

    # Excepciones donde el mapeo liga->pais es incorrecto para un equipo
    # puntual (la MLS es "USA" pero estos 3 clubes tienen sede en Canada).
    # Sin este override, el pais "esperado" (USA) hace que se prefiera el
    # equipo reserva homonimo de EE.UU. (ej. "Toronto FC II") en vez del
    # club real.
    pais_esperado_por_equipo.update({
        "Toronto FC": {"Canada"},
        "Vancouver Whitecaps": {"Canada"},
        "CF Montreal": {"Canada"},
    })
    return pais_esperado_por_equipo


# Equipos que /teams?search= no encuentra bajo ningun nombre/variante
# (verificado consultando /teams?league=...), asi que se fija el id.
EQUIPOS_ID_OVERRIDE = {
    "Al-Ettifaq": 2934,     # Pro League Arabia (id liga 307), Saudi-Arabia
    "Kasımpaşa": 1004,      # Super Lig Turquia (id liga 203), Turkey
    "St. Louis City": 20787,  # el fragmento "Louis City" tambien matchea
                              # "St. Louis City II" (id 18740, reserva),
                              # mismo pais (USA) -- el filtro de pais no
                              # alcanza a desambiguar, se fija el id.
}

# Equipos donde /teams?search= con el nombre tal cual (o las variantes
# genericas de mas abajo) no encuentra nada, pero SI se encuentran con
# un fragmento especifico -- verificado en vivo contra buscar_team_id()
# real para cada uno. No hay una transformacion generica que sirva para
# todos (sacar el guion/punto no alcanza), cada equipo necesita su
# propio fragmento nucleo. El filtro de pais mas abajo sigue aplicando
# sobre estos resultados, asi que sigue siendo necesario para desambiguar
# (ej. "Faisaly" trae tambien un equipo de Jordania, "Ittihad" trae 15
# candidatos de 8 paises distintos).
EQUIPOS_BUSQUEDA_OVERRIDE = {
    "1. FC Heidenheim":    "Heidenheim",
    "1. FC Köln":          "Koln",
    "FC St. Pauli":        "Pauli",
    "A. Italiano":         "Italiano",
    "Al-Ahli Jeddah":      "Ahli Jeddah",
    "Al-Faisaly FC":       "Faisaly",
    "Al-Fateh":            "Fateh",
    "Al-Fayha":            "Fayha",
    "Al-Hazm":             "Hazm",
    "Al-Hilal Saudi FC":   "Hilal Saudi",
    "Al-Ittihad FC":       "Ittihad",
    "Al-Qadisiyah FC":     "Qadisiyah",
    "Atletico-MG":         "Atletico Mineiro",
    "Chapecoense-sc":      "Chapecoense",
    "D. La Serena":        "La Serena",
    "Gençlerbirliği S.K.": "Genclerbirligi",
    "Independ. Rivadavia": "Rivadavia",
    "O'Higgins":           "Higgins",
    "St. Truiden":         "Truiden",
    "U. Catolica":         "Catolica",
    "U.N.A.M. - Pumas":    "Pumas",
}


def buscar_team_id(nombre, pais_esperado_por_equipo, cache_team_id, headers, exigir_pais=False):
    """Resuelve el team_id de api-football para 'nombre', prefiriendo el
    candidato del pais esperado (si se conoce) en vez de tomar ciegamente
    el primer resultado de busqueda -- evita traer el equipo equivocado
    para nombres genericos que existen en varios paises.
    Extraido de actualizar_h2h_desactualizado() para poder reutilizarlo
    desde otros scripts (ej. descarga de jugadores) sin duplicar la logica.
    'cache_team_id' se pasa por referencia para compartir cache entre
    llamadas del mismo script.

    exigir_pais=True (equipos fuera de nivel 1, ver
    actualizar_h2h_desactualizado): sin pais esperado no se busca, y si
    ningun candidato es de ese pais devuelve None en vez del primer
    resultado. Medido el 2026-10-09: "San Rafael" (rival del Prat en Copa
    del Rey) devuelve primero Huracan San Rafael de Argentina; el primer
    resultado habria guardado el equipo equivocado en el cache."""
    if nombre in cache_team_id:
        return cache_team_id[nombre]
    if nombre in EQUIPOS_ID_OVERRIDE:
        cache_team_id[nombre] = EQUIPOS_ID_OVERRIDE[nombre]
        return cache_team_id[nombre]
    import unicodedata
    import time
    sin_acentos = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
    intentos = []
    if nombre in EQUIPOS_BUSQUEDA_OVERRIDE:
        intentos.append(EQUIPOS_BUSQUEDA_OVERRIDE[nombre])
    intentos.append(nombre)
    if "." in nombre:
        intentos.append(nombre.replace(".", ""))
        intentos.append(nombre.split()[0])
    if sin_acentos != nombre and sin_acentos not in intentos:
        intentos.append(sin_acentos)

    # Si sabemos en que pais deberia estar este equipo (por la liga nivel 1
    # donde jugo en nuestro CSV), preferimos el candidato de ese pais en
    # vez de tomar ciegamente el primer resultado de la busqueda, que para
    # nombres genericos (Platense, Nacional, Cerro...) suele traer el
    # equipo equivocado de otro pais.
    paises_esperados = pais_esperado_por_equipo.get(nombre)
    primer_resultado_fallback = None
    if exigir_pais and not paises_esperados:
        return None

    for intento in intentos:
        resp = _get_api("https://v3.football.api-sports.io/teams", headers=headers, params={"search": intento}, timeout=15)
        data = resp.json()
        candidatos = data.get("response") or []
        if candidatos:
            if primer_resultado_fallback is None:
                primer_resultado_fallback = candidatos[0]["team"]["id"]
            if paises_esperados:
                for c in candidatos:
                    if c["team"].get("country") in paises_esperados:
                        tid = c["team"]["id"]
                        cache_team_id[nombre] = tid
                        return tid
            else:
                tid = candidatos[0]["team"]["id"]
                cache_team_id[nombre] = tid
                return tid
        time.sleep(0.15)

    # No se encontro un candidato del pais esperado en ningun intento:
    # usamos el primer resultado como antes, para no perder cobertura en
    # equipos donde no tenemos pais esperado claro o la API no incluye
    # esa variante -- salvo con exigir_pais, donde es preferible no tener
    # el id a guardar el de otro equipo.
    if exigir_pais:
        return None
    cache_team_id[nombre] = primer_resultado_fallback
    return primer_resultado_fallback


MIN_PARTIDOS_H2H = 5  # igual al "last" que pide la consulta headtohead


def identificar_pares_incompletos(df, min_partidos=MIN_PARTIDOS_H2H, dias_frescura=30):
    """Encuentra pares de equipos nivel1 cuyo H2H mas reciente es reciente
    (por eso actualizar_h2h_desactualizado() no los volveria a tocar con el
    chequeo normal de antiguedad) pero tienen menos de min_partidos partidos
    guardados -- el caso donde un partido nuevo traido por la descarga
    regular de la liga "tapa" un hueco de partidos viejos nunca backfillado.
    No incluye pares que nunca tuvieron ningun H2H terminado (categoria
    distinta, se deja fuera a proposito)."""
    import pandas as pd
    from datetime import timedelta

    fecha_dt = pd.to_datetime(df["fecha"], errors="coerce", utc=True)

    equipos_n1 = set()
    for liga in LIGAS_NIVEL_1:
        sub = df[df["liga"] == liga]
        equipos_n1.update(sub["equipo_local"].dropna().unique())
        equipos_n1.update(sub["equipo_visitante"].dropna().unique())

    pares_todos = set()
    for _, row in df.iterrows():
        if row["equipo_local"] in equipos_n1 and row["equipo_visitante"] in equipos_n1:
            pares_todos.add(tuple(sorted([row["equipo_local"], row["equipo_visitante"]])))

    limite = pd.Timestamp.now(tz="UTC") - timedelta(days=dias_frescura)
    resultado = []
    for local, visitante in pares_todos:
        mask_par = (
            ((df["equipo_local"] == local) & (df["equipo_visitante"] == visitante)) |
            ((df["equipo_local"] == visitante) & (df["equipo_visitante"] == local))
        )
        mask_terminado = df["estado"].isin(["FT", "AET", "PEN"])
        h2h_par = fecha_dt[mask_par & mask_terminado]
        if h2h_par.empty:
            continue
        fecha_mas_reciente = h2h_par.max()
        es_reciente = pd.notna(fecha_mas_reciente) and fecha_mas_reciente >= limite
        if es_reciente and len(h2h_par) < min_partidos:
            resultado.append((local, visitante))
    return resultado


def normalizar_liga_h2h(nombre, liga_id=None):
    """Cuando actualizar_h2h_desactualizado() trae un partido de una de las
    45 ligas rastreadas pero con el nombre crudo que devuelve la API (en vez
    del nombre canonico usado en LIGAS), lo mapea al nombre canonico. Ligas
    reales no rastreadas y amistosos/copas de exhibicion se dejan tal cual
    para no perder ese historial.

    Prioriza liga_id sobre el nombre: la API puede devolver el mismo "name"
    para ligas de paises distintos (ej. "Serie A" para Brasil e Italia,
    distinguibles solo por id/country), asi que mapear por nombre solo
    puede etiquetar mal el partido. Si liga_id no viene o no es una de
    nuestras 45 ligas trackeadas, cae al mapeo por nombre de siempre."""
    if liga_id in ID_A_LIGA:
        return ID_A_LIGA[liga_id]
    return MAPEO_LIGAS_H2H.get(nombre, nombre)


def construir_fila(fixture, liga_nombre, pedir_formacion=False):
    # pedir_formacion: 1 pedido extra (/fixtures/lineups) por partido
    # terminado. Solo lo usa la descarga diaria y el resync; el historial de
    # equipos desconocidos tiene un tope de pedidos por equipo y no lo pide.
    f         = fixture.get("fixture", {})
    teams     = fixture.get("teams", {})
    goals     = fixture.get("goals", {})
    fecha     = f.get("date", "")[:19]
    fixture_id = f.get("id")
    local     = normalizar_nombre_equipo(teams.get("home", {}).get("name", "Desconocido"))
    visitante = normalizar_nombre_equipo(teams.get("away", {}).get("name", "Desconocido"))
    goles_l   = _safe_int(goals.get("home"))
    goles_v   = _safe_int(goals.get("away"))
    goles_90_l, goles_90_v = _goles_90(fixture)
    estado    = f.get("status", {}).get("short", "")
    arbitro   = f.get("referee") or ""

    # None (no 0) hasta que se confirme que la API tiene stats para este
    # fixture -- si "stats" viene vacio (partido sin datos detallados en la
    # API, comun en copas de menor cobertura), estos campos deben quedar
    # como dato faltante, no como un 0 real que arruina los promedios.
    # Mismo patron que ya usa el bloque H2H de actualizar_h2h_desactualizado().
    corners_l = corners_v = None
    tarjetas_l = tarjetas_v = None
    tiros_arco_l = tiros_arco_v = None
    tiros_total_l = tiros_total_v = None
    faltas_l = faltas_v = None
    rojas_l = rojas_v = None
    posesion_l = posesion_v = None
    xg_l = xg_v = None
    atajadas_l = atajadas_v = None
    estilo = {c: None for c in COLUMNAS_ESTILO}
    formaciones = {"formacion_local": None, "formacion_visitante": None}

    if estado in ("FT", "AET"):
        stats = obtener_estadisticas_partido(fixture_id)
        estilo = extraer_estadisticas_estilo(stats, local)
        if stats:
            # Tarjetas rojas es la UNICA metrica de esta lista que arranca en
            # 0 en vez de en None. La API devuelve "Red Cards": null (no 0)
            # en la enorme mayoria de partidos sin expulsiones -- verificado
            # en vivo, 74% de una muestra al azar de partidos con este patron
            # eran en realidad 0 reales, no dato faltante. Para el resto de
            # las metricas (corners, amarillas, tiros, faltas, posesion) null
            # SI significa dato no trackeado de verdad, asi que esas quedan
            # en None hasta confirmar un valor real mas abajo. No "arregles"
            # rojas_l/rojas_v a None pensando que es el mismo bug -- es a
            # proposito.
            rojas_l = rojas_v = 0
        for equipo_stats in stats:
            nombre_equipo = normalizar_nombre_equipo(equipo_stats.get("team", {}).get("name", ""))
            es_local = nombre_equipo == local
            for stat in equipo_stats.get("statistics", []):
                tipo        = stat.get("type", "")
                valor_bruto = stat.get("value")
                valor       = _safe_int(valor_bruto) if valor_bruto is not None else None
                if tipo == "Corner Kicks":
                    if es_local: corners_l      = valor
                    else:         corners_v      = valor
                elif tipo == "Yellow Cards":
                    if es_local: tarjetas_l     = valor
                    else:         tarjetas_v     = valor
                elif tipo == "Fouls":
                    if es_local: faltas_l       = valor
                    else:         faltas_v       = valor
                elif tipo == "Ball Possession":
                    if valor_bruto is not None:
                        val_limpio = str(valor_bruto).replace("%", "")
                        val_num = int(val_limpio) if val_limpio.isdigit() else None
                    else:
                        val_num = None
                    if es_local: posesion_l     = val_num
                    else:         posesion_v     = val_num
                elif tipo == "Red Cards":
                    valor_rojas = _safe_int(valor_bruto)  # null -> 0 a proposito, ver comentario arriba
                    if es_local: rojas_l        = valor_rojas
                    else:         rojas_v        = valor_rojas
                elif tipo == "Shots on Goal":
                    if es_local: tiros_arco_l   = valor
                    else:         tiros_arco_v   = valor
                elif tipo == "Total Shots":
                    if es_local: tiros_total_l  = valor
                    else:         tiros_total_v  = valor
                elif tipo == "Goalkeeper Saves":
                    # Cobertura confirmada en vivo para ligas de club (no
                    # exclusivo de Mundial 2026) -- ver conversacion de
                    # diseno de atajadas. None si no viene, nunca 0.
                    if es_local: atajadas_l     = valor
                    else:         atajadas_v     = valor
                elif tipo == "expected_goals":
                    # Cobertura muy despareja entre competencias (100% en
                    # Premier League/La Liga/Serie A, 0% en Champions
                    # League y en casi todas las copas -- verificado en
                    # vivo). None cuando no viene, nunca 0 -- el fallback
                    # a goles reales en estadisticas_equipo_ultimos10()
                    # depende de que esto sea None y no un cero falso.
                    valor_xg = _safe_float(valor_bruto)
                    if es_local: xg_l = valor_xg
                    else:         xg_v = valor_xg

    # Obtener datos de mitad (goles y tarjetas por 1T/2T)
    mitad = {"goles_local_1t": None, "goles_local_2t": None,
             "goles_visitante_1t": None, "goles_visitante_2t": None,
             "tarjetas_local_1t": None, "tarjetas_local_2t": None,
             "tarjetas_visitante_1t": None, "tarjetas_visitante_2t": None,
             "minutos_goles_local": None, "minutos_goles_visitante": None}
    if estado in ("FT", "AET", "PEN"):
        try:
            mitad = obtener_datos_mitad(fixture_id, local, visitante)
            # Verificar que cuadre
            if (mitad["goles_local_1t"] + mitad["goles_local_2t"]) != goles_l or                (mitad["goles_visitante_1t"] + mitad["goles_visitante_2t"]) != goles_v:
                mitad = {"goles_local_1t": None, "goles_local_2t": None,
                         "goles_visitante_1t": None, "goles_visitante_2t": None,
                         "tarjetas_local_1t": None, "tarjetas_local_2t": None,
                         "tarjetas_visitante_1t": None, "tarjetas_visitante_2t": None,
                         "minutos_goles_local": None, "minutos_goles_visitante": None}
        except Exception:
            pass
        if pedir_formacion:
            try:
                formaciones = obtener_formaciones(fixture_id, local)
            except Exception:
                pass

    return {
        "fecha":                fecha,
        "fixture_id":           fixture_id,
        "estado":               estado,
        "liga":                 liga_nombre,
        "equipo_local":         local,
        "equipo_visitante":     visitante,
        "goles_local":          goles_l,
        "goles_visitante":      goles_v,
        "goles_90_local":       goles_90_l,
        "goles_90_visitante":   goles_90_v,
        "corners_local":        corners_l,
        "corners_visitante":    corners_v,
        "tarjetas_local":       tarjetas_l,
        "tarjetas_visitante":   tarjetas_v,
        "tiros_arco_local":     tiros_arco_l,
        "tiros_arco_visitante": tiros_arco_v,
        "tiros_total_local":    tiros_total_l,
        "tiros_total_visitante":tiros_total_v,
        "xg_local":             xg_l,
        "xg_visitante":         xg_v,
        "atajadas_local":       atajadas_l,
        "atajadas_visitante":   atajadas_v,
        "goles_local_1t":       mitad["goles_local_1t"],
        "goles_local_2t":       mitad["goles_local_2t"],
        "goles_visitante_1t":   mitad["goles_visitante_1t"],
        "goles_visitante_2t":   mitad["goles_visitante_2t"],
        "tarjetas_local_1t":    mitad["tarjetas_local_1t"],
        "tarjetas_local_2t":    mitad["tarjetas_local_2t"],
        "tarjetas_visitante_1t":mitad["tarjetas_visitante_1t"],
        "tarjetas_visitante_2t":mitad["tarjetas_visitante_2t"],
        "faltas_local":         faltas_l,
        "faltas_visitante":     faltas_v,
        "tarjetas_rojas_local":     rojas_l,
        "tarjetas_rojas_visitante": rojas_v,
        "posesion_local":       posesion_l,
        "posesion_visitante":   posesion_v,
        "arbitro":              arbitro,
        "minutos_goles_local":     mitad["minutos_goles_local"],
        "minutos_goles_visitante": mitad["minutos_goles_visitante"],
        **formaciones,
        **estilo,
    }


TERMINADOS_FUSION = ("FT", "AET", "PEN")
STATS_FUSION = ["corners_local", "corners_visitante", "tiros_arco_local", "tiros_arco_visitante",
                "tiros_total_local", "tiros_total_visitante", "posesion_local", "posesion_visitante"]


def fusionar_sin_perder(df_existente, df_nuevo, etiqueta="descarga"):
    """Une df_nuevo sobre df_existente por fixture_id (gana la fila nueva),
    pero si el partido ya estaba terminado y la fila nueva tambien lo esta,
    los campos que la API devolvio vacios se rellenan con lo que ya habia.

    12/12/2026: la descarga diaria vuelve a pedir los partidos desde 2 dias
    antes del ultimo terminado de cada liga y reconstruye cada fila con un
    /fixtures/statistics nuevo. Cuando ese pedido volvia vacio (timeout o la
    API sin stats ese rato), la fila nueva pisaba entera a la vieja y se
    perdian estadisticas ya guardadas: verificar_descarga.py freno las
    corridas del 08, 10, 11 y 12/12 (6 a 10 partidos por corrida).
    Un valor nuevo no vacio siempre gana (correcciones de la API)."""
    df_nuevo = df_nuevo.copy()
    viejos = df_existente[df_existente["fixture_id"].notna()
                          & df_existente["estado"].isin(TERMINADOS_FUSION)]
    viejos = viejos.assign(fixture_id=viejos["fixture_id"].astype("int64"))
    viejos = viejos.drop_duplicates("fixture_id", keep="last").set_index("fixture_id")

    ids_nuevos = pd.to_numeric(df_nuevo["fixture_id"], errors="coerce")
    mask = (ids_nuevos.isin(viejos.index) & df_nuevo["estado"].isin(TERMINADOS_FUSION)).to_numpy()
    protegidos = []
    if mask.any():
        cols = [c for c in df_nuevo.columns if c in viejos.columns and c != "fixture_id"]
        ids = ids_nuevos[mask].astype("int64").to_numpy()
        actual = df_nuevo.loc[mask, cols].reset_index(drop=True)
        previo = viejos.loc[ids, cols].reset_index(drop=True)
        hueco = actual.isna() & previo.notna()
        stats = [c for c in STATS_FUSION if c in cols]
        protegidos = [int(i) for i, s in zip(ids, hueco[stats].any(axis=1)) if s]
        relleno = actual.mask(hueco, previo)
        relleno.index = df_nuevo.index[mask]
        for c in cols:
            df_nuevo[c] = df_nuevo[c].astype(object)
            df_nuevo.loc[mask, c] = relleno[c].astype(object)

    if protegidos:
        muestra = ", ".join(str(i) for i in protegidos[:15])
        print(f"  [{etiqueta}] {len(protegidos)} terminados volvieron sin estadisticas de la API: "
              f"se conservan las ya guardadas (fixture_id {muestra}{' ...' if len(protegidos) > 15 else ''})")

    df = pd.concat([df_existente, df_nuevo], ignore_index=True)
    return df.drop_duplicates(subset=["fixture_id"], keep="last"), protegidos


def obtener_ultima_fecha_liga(liga_nombre):
    try:
        df = pd.read_csv(CSV_SALIDA)
        partidos = df[(df["liga"] == liga_nombre) & (df["estado"].isin(["FT", "AET", "PEN"]))]
        if partidos.empty:
            return None
        return str(partidos["fecha"].max())[:10]
    except Exception:
        return None


GRACIA_HORAS_RESYNC = 3   # tiempo de sobra para que cualquier partido
                          # (con alargue/penales incluido) haya terminado
DIAS_MAX_RESYNC = 10      # mas alla de esto, probablemente pospuesto o
                          # cancelado -- no reintentar para siempre
LOTE_IDS_RESYNC = 20      # limite de /fixtures?ids= de la API, confirmado en vivo
LIMITE_LLAMADAS_RESYNC = 15  # hasta ~300 partidos por corrida (15*20)


def resincronizar_resultados_ns():
    """Vuelve a consultar el estado real de partidos que siguen marcados
    NS en el CSV pero cuyo horario programado ya paso hace mas de
    GRACIA_HORAS_RESYNC -- indica que el resultado real (FT, en curso,
    pospuesto) todavia no se reflejo, tipicamente porque el cron anterior
    corrio antes de que el partido empezara.

    Corre PRIMERO en la secuencia del cron (antes de
    actualizar_h2h_desactualizado() y backfillear_equipos_desconocidos_
    internacionales()) para que ambos trabajen con estados frescos.

    Sin este paso, un partido de una liga TRACKEADA se autocorrige solo
    al dia siguiente (la descarga regular por liga lo vuelve a traer),
    pero uno de una liga AUTO-DETECTADA (ver ligas_auto_detectadas.json)
    nunca se refresca solo -- esas ligas a proposito no estan en el loop
    de descarga diaria (LIGAS), asi que sin este resync quedarian en NS
    para siempre despues del backfill inicial."""
    import time
    headers = {"x-apisports-key": API_KEY}

    df = pd.read_csv(CSV_SALIDA, encoding="utf-8-sig")
    df["fecha_dt"] = pd.to_datetime(df["fecha"], errors="coerce", utc=True)
    ahora = pd.Timestamp.now(tz="UTC")

    candidatos = df[
        (df["estado"] == "NS") &
        (df["fecha_dt"] < ahora - timedelta(hours=GRACIA_HORAS_RESYNC)) &
        (df["fecha_dt"] >= ahora - timedelta(days=DIAS_MAX_RESYNC))
    ]
    if candidatos.empty:
        print("  Sin partidos NS desactualizados para resincronizar")
        return

    fixture_ids = candidatos["fixture_id"].dropna().astype(int).tolist()
    print(f"  Partidos NS con horario ya pasado (candidatos a resincronizar): {len(fixture_ids)}")

    actualizaciones = {}
    llamadas = 0

    for i in range(0, len(fixture_ids), LOTE_IDS_RESYNC):
        if llamadas >= LIMITE_LLAMADAS_RESYNC:
            print(f"  Limite de {LIMITE_LLAMADAS_RESYNC} llamadas alcanzado, se completara en la proxima corrida")
            break
        lote = fixture_ids[i:i + LOTE_IDS_RESYNC]
        try:
            resp = _get_api(
                f"{BASE_URL}/fixtures",
                headers=headers,
                params={"ids": "-".join(str(fid) for fid in lote)},
                timeout=15
            )
            llamadas += 1
            for f in resp.json().get("response", []):
                fid = f["fixture"]["id"]
                fila_actual = df.loc[df["fixture_id"] == fid]
                if fila_actual.empty:
                    continue
                liga_original = fila_actual["liga"].iloc[0]
                actualizaciones[fid] = construir_fila(f, liga_original, pedir_formacion=True)
        except Exception as e:
            print(f"  ERROR consultando lote de resync: {e}")
        time.sleep(0.15)

    if not actualizaciones:
        print(f"  {llamadas} llamadas hechas, ningun partido resuelto todavia (siguen en curso o sin cambios)")
        return

    # El loop de abajo solo escribe campos que ya existen en df.columns:
    # sin esto, goles_90 se perderia en silencio si el resync corre antes
    # que cualquier fila nueva haya creado las columnas.
    for col in ("goles_90_local", "goles_90_visitante", *COLUMNAS_ESTILO, *COLUMNAS_PARTIDO_ESTILO):
        if col not in df.columns:
            df[col] = pd.NA

    for fid, fila_nueva in actualizaciones.items():
        idx = df.index[df["fixture_id"] == fid]
        for campo, valor in fila_nueva.items():
            if campo in df.columns:
                df.loc[idx, campo] = valor

    df.to_csv(CSV_SALIDA, index=False, encoding="utf-8-sig")
    print(f"  {len(actualizaciones)} partidos resincronizados de {len(fixture_ids)} candidatos ({llamadas} llamadas)")


# H2H: solo pares con partido en los proximos DIAS_VENTANA_H2H dias y con
# menos de MIN_PARTIDOS_H2H cruces guardados. Antes se revisaban TODOS los
# pares de nivel 1 con el ultimo cruce de hace mas de 30 dias o incompletos:
# 3740 pares por corrida (tope 3000), 2848 de ellos ya con sus 5 cruces --
# se pedian todos los dias sin traer nada (2026-09-26: ~3000 pedidos, 5
# filas nuevas). Un partido nuevo entre dos equipos rastreados ya lo trae
# la descarga regular por liga, asi que el refresco de pares "viejos" se
# elimino por decision del usuario.
DIAS_VENTANA_H2H = 3
# Un par ya consultado no se vuelve a pedir durante estos dias: si la API
# devolvio menos de MIN_PARTIDOS_H2H cruces es porque no hay mas, y se usa
# lo que hay -- nunca se inventan partidos. Sin esta memoria, un par con
# solo 3 cruces en la historia se pediria en cada corrida para siempre
# (y 4 corridas por dia lo multiplicarian por 4).
DIAS_REINTENTO_H2H = 7
H2H_CONSULTADOS_PATH = "h2h_consultados.json"
LIMITE_LLAMADAS_H2H = 300  # backstop; lo esperado es ~50 pares por corrida


def _clave_par(a, b):
    return " | ".join(sorted([a, b]))


def _cargar_h2h_consultados(path=None):
    path = path or H2H_CONSULTADOS_PATH
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _guardar_h2h_consultados(consultados, ahora, path=None):
    """Guarda la memoria descartando entradas que ya no bloquean nada (mas
    viejas que DIAS_REINTENTO_H2H), para que el archivo no crezca sin fin."""
    limite = ahora - timedelta(days=DIAS_REINTENTO_H2H)
    vigentes = {k: v for k, v in consultados.items() if pd.Timestamp(v) >= limite}
    with open(path or H2H_CONSULTADOS_PATH, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(vigentes.items())), f, ensure_ascii=False, indent=2)


def seleccionar_pares_h2h(df, consultados, ahora):
    """Pares (local, visitante) a consultar, del partido mas cercano al mas
    lejano: partido NS (de cualquier equipo, no solo de nivel 1 -- desde
    2026-10-09) entre ahora y
    ahora + DIAS_VENTANA_H2H dias, con menos de MIN_PARTIDOS_H2H cruces
    terminados guardados, y no consultado en los ultimos DIAS_REINTENTO_H2H
    dias. Devuelve (pares, omitidos_por_memoria)."""
    df = df.reset_index(drop=True)  # las mascaras de abajo se alinean por indice
    fecha_dt = pd.to_datetime(df["fecha"], errors="coerce", utc=True)
    proximos = df[
        (df["estado"] == "NS") & (fecha_dt >= ahora) &
        (fecha_dt <= ahora + timedelta(days=DIAS_VENTANA_H2H))
    ].assign(_f=fecha_dt).sort_values("_f")

    terminados = df[df["estado"].isin(["FT", "AET", "PEN"])]
    cruces = {}
    for a, b in zip(terminados["equipo_local"], terminados["equipo_visitante"]):
        k = _clave_par(a, b)
        cruces[k] = cruces.get(k, 0) + 1

    limite_memoria = ahora - timedelta(days=DIAS_REINTENTO_H2H)
    pares, vistos, omitidos = [], set(), 0
    for local, visitante in zip(proximos["equipo_local"], proximos["equipo_visitante"]):
        k = _clave_par(local, visitante)
        if k in vistos or cruces.get(k, 0) >= MIN_PARTIDOS_H2H:
            continue
        vistos.add(k)
        ultima = consultados.get(k)
        if ultima and pd.Timestamp(ultima) >= limite_memoria:
            omitidos += 1
            continue
        pares.append((local, visitante))
    return pares, omitidos


def actualizar_h2h_desactualizado(df, pares_forzados=None):
    """Completa el H2H (ultimos MIN_PARTIDOS_H2H cruces) de los partidos de
    los proximos DIAS_VENTANA_H2H dias -- ver seleccionar_pares_h2h().

    pares_forzados: si se pasa una lista de pares (local, visitante), se usa
    tal cual en vez de seleccionarlos (sin ventana ni memoria) -- para
    backfills dirigidos a un subconjunto puntual (ver
    backfill_h2h_incompleto.py)."""
    import time
    headers = {"x-apisports-key": API_KEY}

    df["fecha_dt"] = pd.to_datetime(df["fecha"], errors="coerce", utc=True)
    equipos_n1 = set()
    for liga in LIGAS_NIVEL_1:
        sub = df[df["liga"] == liga]
        equipos_n1.update(sub["equipo_local"].dropna().unique())
        equipos_n1.update(sub["equipo_visitante"].dropna().unique())

    # LIGA_A_PAIS, EQUIPOS_ID_OVERRIDE, EQUIPOS_BUSQUEDA_OVERRIDE y
    # buscar_team_id() ahora son de nivel de modulo (ver arriba de este
    # archivo) para poder reutilizarlos desde otros scripts sin duplicar
    # la logica de desambiguacion por pais.
    pais_esperado_por_equipo = construir_pais_esperado_por_equipo(df)

    ahora_utc = pd.Timestamp.now(tz="UTC")
    consultados = _cargar_h2h_consultados()

    # Id exacto de cada equipo, del propio partido que esta por jugarse
    # (2026-10-12). La busqueda por nombre habia dejado en el cache el id de
    # un club homonimo del MISMO pais -- por eso el chequeo de pais no lo
    # frenaba -- en 9 equipos (Atletico-MG 117 en vez de 1062, Austin = Austin
    # Bold, Charlotte = Charlotte Independence, Masr = AL Masry...): la
    # consulta de cruces volvia vacia, el par quedaba "consultado" 7 dias y
    # el H2H incompleto (Atletico-MG vs Santos: 3 cruces de 5). Si el cache
    # tenia otro id se corrige, y los pares de ese equipo salen de la
    # memoria para consultarse de nuevo, ahora con el id correcto.
    cache_team_id = _cargar_cache_team_ids()
    if pares_forzados is None:
        corregidos = corregir_cache_con_partidos(cache_team_id, ids_de_partidos_proximos(df, ahora_utc))
        if corregidos:
            destrabados = destrabar_pares(consultados, corregidos)
            for equipo, (anterior, nuevo) in sorted(corregidos.items()):
                print(f"  team_id corregido {equipo}: {anterior} -> {nuevo} (el del cache era de otro equipo)")
            print(f"  Pares que vuelven a consultarse por tener un equipo corregido: {destrabados}")
            _guardar_cache_team_ids(cache_team_id)
            _guardar_h2h_consultados(consultados, ahora_utc)

    if pares_forzados is not None:
        pares_desactualizados = list(pares_forzados)
        print(f"  Pares forzados (backfill dirigido): {len(pares_desactualizados)}")
    else:
        pares_desactualizados, omitidos = seleccionar_pares_h2h(df, consultados, ahora_utc)
        print(f"  Pares con partido en los proximos {DIAS_VENTANA_H2H} dias y menos de {MIN_PARTIDOS_H2H} "
              f"cruces: {len(pares_desactualizados)} a consultar, {omitidos} omitidos (consultados hace "
              f"menos de {DIAS_REINTENTO_H2H} dias)")

    if not pares_desactualizados:
        return

    # Cache de team_id precargado desde disco (arriba) -- ver
    # _cargar_cache_team_ids(). El id de un equipo no cambia de un dia a
    # otro, asi que esto evita volver a resolverlos todos desde cero en cada
    # corrida.
    print(f"  Cache de team_id precargado: {len(cache_team_id)} equipos")

    fixture_ids_existentes = set(df["fixture_id"].dropna().astype(int))
    filas_nuevas = []
    procesados = 0
    agregados = 0
    errores = 0
    sin_id = 0

    for local, visitante in pares_desactualizados:
        if procesados >= LIMITE_LLAMADAS_H2H:
            print(f"  Limite de {LIMITE_LLAMADAS_H2H} llamadas alcanzado, se completara en la proxima corrida")
            break
        try:
            # Equipos fuera de nivel 1: el id normalmente ya esta en el cache
            # desde la descarga de sus partidos; si no, solo se acepta el
            # candidato del pais esperado, nunca el primer resultado.
            tid_local = buscar_team_id(local, pais_esperado_por_equipo, cache_team_id, headers,
                                       exigir_pais=local not in equipos_n1)
            tid_visitante = buscar_team_id(visitante, pais_esperado_por_equipo, cache_team_id, headers,
                                           exigir_pais=visitante not in equipos_n1)
            if not tid_local or not tid_visitante:
                sin_id += 1
                print(f"  Sin team_id confiable, se saltea: {local} vs {visitante}")
                continue

            resp_h2h = _get_api(
                "https://v3.football.api-sports.io/fixtures/headtohead",
                headers=headers,
                params={"h2h": f"{tid_local}-{tid_visitante}", "last": 5},
                timeout=15
            )
            data_h2h = resp_h2h.json()
            # Solo una respuesta valida cuenta como consultada: un error de la
            # API (cuota, 5xx) deja el par para reintentar en la proxima corrida.
            if resp_h2h.status_code == 200 and not data_h2h.get("errors"):
                consultados[_clave_par(local, visitante)] = ahora_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

            for f in data_h2h.get("response", []):
                fid = f["fixture"]["id"]
                if fid in fixture_ids_existentes:
                    continue
                estado = f["fixture"]["status"]["short"]
                if estado not in ("FT", "AET", "PEN"):
                    continue
                nombre_local_real = normalizar_nombre_equipo(f["teams"]["home"]["name"])
                nombre_visit_real = normalizar_nombre_equipo(f["teams"]["away"]["name"])
                corners_l = corners_v = None
                tarjetas_l = tarjetas_v = None
                tiros_arco_l = tiros_arco_v = None
                tiros_total_l = tiros_total_v = None
                faltas_l = faltas_v = None
                rojas_l = rojas_v = None
                posesion_l = posesion_v = None
                xg_l = xg_v = None
                atajadas_l = atajadas_v = None
                estilo = {c: None for c in COLUMNAS_ESTILO}
                try:
                    stats_partido = obtener_estadisticas_partido(fid)
                    estilo = extraer_estadisticas_estilo(stats_partido, nombre_local_real)
                    if stats_partido:
                        # rojas_l/rojas_v: null API -> 0 a proposito, ver el
                        # mismo comentario en construir_fila().
                        rojas_l = rojas_v = 0
                    for equipo_stats in stats_partido:
                        nombre_equipo_stats = normalizar_nombre_equipo(equipo_stats.get("team", {}).get("name", ""))
                        es_local_stats = nombre_equipo_stats == nombre_local_real
                        for stat in equipo_stats.get("statistics", []):
                            tipo        = stat.get("type", "")
                            valor_bruto = stat.get("value")
                            valor       = _safe_int(valor_bruto) if valor_bruto is not None else None
                            if tipo == "Corner Kicks":
                                if es_local_stats: corners_l = valor
                                else: corners_v = valor
                            elif tipo == "Yellow Cards":
                                if es_local_stats: tarjetas_l = valor
                                else: tarjetas_v = valor
                            elif tipo == "Fouls":
                                if es_local_stats: faltas_l = valor
                                else: faltas_v = valor
                            elif tipo == "Ball Possession":
                                if valor_bruto is not None:
                                    val_limpio = str(valor_bruto).replace("%", "")
                                    val_num = int(val_limpio) if val_limpio.isdigit() else None
                                else:
                                    val_num = None
                                if es_local_stats: posesion_l = val_num
                                else: posesion_v = val_num
                            elif tipo == "Red Cards":
                                valor_rojas = _safe_int(valor_bruto)  # null -> 0 a proposito
                                if es_local_stats: rojas_l = valor_rojas
                                else: rojas_v = valor_rojas
                            elif tipo == "Shots on Goal":
                                if es_local_stats: tiros_arco_l = valor
                                else: tiros_arco_v = valor
                            elif tipo == "Total Shots":
                                if es_local_stats: tiros_total_l = valor
                                else: tiros_total_v = valor
                            elif tipo == "Goalkeeper Saves":
                                if es_local_stats: atajadas_l = valor
                                else: atajadas_v = valor
                            elif tipo == "expected_goals":
                                # None cuando no viene, nunca 0 -- mismo
                                # criterio que construir_fila().
                                valor_xg = _safe_float(valor_bruto)
                                if es_local_stats: xg_l = valor_xg
                                else: xg_v = valor_xg
                except Exception:
                    pass

                filas_nuevas.append({
                    "fecha": f["fixture"]["date"][:19],
                    "fixture_id": fid,
                    "estado": estado,
                    "liga": normalizar_liga_h2h(f["league"]["name"], f["league"].get("id")),
                    "equipo_local": nombre_local_real,
                    "equipo_visitante": nombre_visit_real,
                    "goles_local": f["goals"]["home"],
                    "goles_visitante": f["goals"]["away"],
                    "goles_90_local": _goles_90(f)[0],
                    "goles_90_visitante": _goles_90(f)[1],
                    "corners_local": corners_l,
                    "corners_visitante": corners_v,
                    "tarjetas_local": tarjetas_l,
                    "tarjetas_visitante": tarjetas_v,
                    "tiros_arco_local": tiros_arco_l,
                    "tiros_arco_visitante": tiros_arco_v,
                    "tiros_total_local": tiros_total_l,
                    "tiros_total_visitante": tiros_total_v,
                    "faltas_local": faltas_l,
                    "faltas_visitante": faltas_v,
                    "tarjetas_rojas_local": rojas_l,
                    "tarjetas_rojas_visitante": rojas_v,
                    "xg_local": xg_l,
                    "xg_visitante": xg_v,
                    "atajadas_local": atajadas_l,
                    "atajadas_visitante": atajadas_v,
                    **estilo,
                })
                fixture_ids_existentes.add(fid)
                agregados += 1

            procesados += 1
            time.sleep(0.15)

        except Exception:
            errores += 1

    print(f"  Procesados: {procesados} | Enfrentamientos H2H nuevos agregados: {agregados} | "
          f"Errores: {errores} | Sin team_id confiable: {sin_id}")

    _guardar_cache_team_ids(cache_team_id)
    print(f"  Cache de team_id guardado: {len([v for v in cache_team_id.values() if v is not None])} equipos")
    _guardar_h2h_consultados(consultados, ahora_utc)

    if filas_nuevas:
        df_nuevo_h2h = pd.DataFrame(filas_nuevas)
        df_actual = pd.read_csv(CSV_SALIDA, encoding="utf-8-sig")
        df_actualizado, _ = fusionar_sin_perder(df_actual, df_nuevo_h2h, "H2H")
        df_actualizado.to_csv(CSV_SALIDA, index=False, encoding="utf-8-sig")
        print(f"  CSV actualizado con {len(filas_nuevas)} enfrentamientos H2H nuevos")


def _cargar_ligas_auto_detectadas():
    import json
    import os
    if not os.path.exists(LIGAS_AUTO_DETECTADAS_PATH):
        return {}
    try:
        with open(LIGAS_AUTO_DETECTADAS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _guardar_ligas_auto_detectadas(auto):
    import json
    with open(LIGAS_AUTO_DETECTADAS_PATH, "w", encoding="utf-8") as f:
        json.dump(auto, f, ensure_ascii=False, indent=2)


def _normalizar_para_colision_liga(nombre):
    import unicodedata
    sin_acentos = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode("ascii")
    return sin_acentos.strip().lower()


def _registrar_liga_auto_detectada(liga_id, nombre_crudo, pais_api, auto_cache):
    """Genera un nombre canonico seguro para una liga nunca vista (id_liga
    de la API como clave, fuente de verdad sin ambiguedad) y lo agrega a
    auto_cache SOLO si no colisiona (case/acento-insensitive) con
    LIGAS_VALIDAS ni con otra liga ya auto-detectada -- si colisiona, se
    deja afuera y se loguea para revision manual en vez de arriesgar
    mezclar el historial de dos ligas distintas bajo el mismo nombre
    (mismo criterio de 'fallar cerrado' que el resto del pipeline).
    Devuelve True si se agrego, False si no (ya existia o colisiono)."""
    liga_id_str = str(liga_id)
    if liga_id_str in auto_cache:
        return False

    if pais_api and pais_api.lower() not in nombre_crudo.lower():
        nombre_candidato = f"{nombre_crudo} {pais_api}"
    else:
        nombre_candidato = nombre_crudo

    clave = _normalizar_para_colision_liga(nombre_candidato)
    existentes = {_normalizar_para_colision_liga(n) for n in LIGAS_VALIDAS}
    existentes |= {_normalizar_para_colision_liga(n) for n in auto_cache.values()}
    if clave in existentes:
        print(f"    ADVERTENCIA: liga nueva '{nombre_candidato}' (id={liga_id}) "
              f"colisiona con una liga ya trackeada -- no se agrega, revisar a mano")
        return False

    auto_cache[liga_id_str] = nombre_candidato
    print(f"    Liga nueva agregada a ligas_auto_detectadas.json: '{nombre_candidato}' (id={liga_id})")
    return True


def seleccionar_equipos_desconocidos(df, ahora):
    """Equipos a revisar, del partido mas proximo al mas lejano: juegan
    Champions/Europa/Conference/Libertadores/Sudamericana (partido NS) entre
    48 h atras y 48 h adelante, y no tienen ningun partido en las ligas que
    seguimos fuera de esas copas -- su historial no llega por la descarga
    regular. Entran SIEMPRE, tengan los partidos que tengan: asi se
    actualizan antes de cada partido internacional (antes solo entraban
    con menos de 10 filas y despues no se tocaban mas)."""
    fecha_dt = pd.to_datetime(df["fecha"], errors="coerce", utc=True)
    # Ventana simetrica: tambien agarra partidos que YA deberian haber
    # arrancado segun su horario programado pero siguen en NS (sin
    # resincronizar todavia -- ver resincronizar_resultados_ns(), que
    # corre antes en el cron; esto es la red de seguridad).
    proximos = df[
        (df["estado"] == "NS") & df["liga"].isin(LIGAS_INTL_FOCUS_DESCONOCIDOS) &
        (fecha_dt >= ahora - timedelta(hours=48)) & (fecha_dt <= ahora + timedelta(days=2))
    ].assign(_f=fecha_dt)

    ligas_seguidas = {c["liga"] for c in LIGAS} - set(LIGAS_INTL_FOCUS_DESCONOCIDOS)
    seguidos = df[df["liga"].isin(ligas_seguidas)]
    equipos_seguidos = set(seguidos["equipo_local"]) | set(seguidos["equipo_visitante"])

    fecha_por_equipo = {}
    for _, row in proximos.iterrows():
        for equipo in (row["equipo_local"], row["equipo_visitante"]):
            if equipo in equipos_seguidos:
                continue
            if equipo not in fecha_por_equipo or row["_f"] < fecha_por_equipo[equipo]:
                fecha_por_equipo[equipo] = row["_f"]
    return sorted(fecha_por_equipo, key=lambda e: fecha_por_equipo[e])


def completar_historial_equipo(team_id, fixture_ids_existentes, auto_ligas, headers):
    """Filas que le faltan a un equipo para tener sus
    PARTIDOS_OFICIALES_EQUIPO_DESCONOCIDO partidos oficiales terminados mas
    recientes (cualquier competicion; sin amistosos, juveniles, reserva ni
    femenino). Un equipo que ya los tiene cuesta 1 pedido y no agrega nada.
    Devuelve (filas, pedidos, oficiales_encontrados, ligas_nuevas); pedidos
    es lo que realmente se pidio a la API (contador de _get_api)."""
    pedidos_antes = sum(_PEDIDOS["por_paso"].values())
    resp = _get_api(
        f"{BASE_URL}/fixtures",
        headers=headers,
        params={"team": team_id, "last": PARTIDOS_A_PEDIR_EQUIPO_DESCONOCIDO},
        timeout=15
    )
    partidos = resp.json().get("response", [])
    partidos.sort(key=lambda f: f["fixture"]["date"], reverse=True)
    oficiales = [
        f for f in partidos
        if f["fixture"]["status"]["short"] in ("FT", "AET", "PEN")
        and not any(palabra in f["league"]["name"].lower() for palabra in PALABRAS_NO_COMPETITIVAS)
    ][:PARTIDOS_OFICIALES_EQUIPO_DESCONOCIDO]

    filas, ligas_nuevas = [], False
    for f in oficiales:
        fid = f["fixture"]["id"]
        if fid in fixture_ids_existentes:
            continue
        liga_cruda = f["league"]["name"]
        liga_id_api = f["league"].get("id")

        # IMPORTANTE: se resuelve por id ANTES que por nombre, y SIEMPRE --
        # normalizar_liga_h2h() a secas no alcanza aca, porque su fallback
        # por nombre puede devolver un string que por pura coincidencia YA
        # es una liga trackeada de OTRO pais (ej. "Bundesliga" de Austria,
        # id distinto al 78 de Alemania, pero mismo nombre crudo: 4 partidos
        # de Red Bull Salzburg se colaron como Bundesliga alemana antes de
        # este criterio).
        if liga_id_api in ID_A_LIGA:
            liga_nombre = ID_A_LIGA[liga_id_api]
        elif liga_id_api is not None and str(liga_id_api) in auto_ligas:
            liga_nombre = auto_ligas[str(liga_id_api)]
        elif liga_id_api is not None:
            if _registrar_liga_auto_detectada(liga_id_api, liga_cruda, f["league"].get("country"), auto_ligas):
                ligas_nuevas = True
                liga_nombre = auto_ligas[str(liga_id_api)]
            else:
                # Colision con una liga ya trackeada bajo otro id, o id no
                # numerico -- se descarta el partido en vez de guardarlo
                # con un nombre que se confundiria con la liga real.
                continue
        else:
            # Sin id de liga en la respuesta (raro): no hay forma segura de
            # desambiguar, se descarta.
            continue

        filas.append(construir_fila(f, liga_nombre))
        fixture_ids_existentes.add(fid)
    pedidos = sum(_PEDIDOS["por_paso"].values()) - pedidos_antes
    return filas, pedidos, len(oficiales), ligas_nuevas


def backfillear_equipos_desconocidos_internacionales():
    """Completa y mantiene al dia el historial de los equipos que juegan
    Champions/Europa/Conference League o Copa Libertadores/Sudamericana en
    las proximas 48h y vienen de una liga que no seguimos (ej. Bodo/Glimt
    de Noruega): sus ultimos PARTIDOS_OFICIALES_EQUIPO_DESCONOCIDO partidos
    oficiales de cualquier competicion, para que el modelo tenga forma real.
    El nivelado de fuerza entre ligas ya lo resuelven el Elo casero y
    ajuste_liga_clubes una vez que hay historial.

    El team_id sale del propio partido internacional descargado en esta
    corrida (_IDS_DE_PARTIDOS), nunca de una busqueda por nombre: la
    busqueda rechazaba nombres con simbolos ("Bodo/Glimt") y el primer
    resultado dejo ids de otro club en el cache (Viking -> Vikingur
    Reykjavik de Islandia, OFI -> Levski Sofia; medido el 2026-10-10). Si
    el cache tenia otro id, se corrige. Sin id del partido el equipo se
    saltea.

    Relee el CSV de disco para incluir lo que actualizar_h2h_desactualizado()
    haya agregado justo antes en la misma corrida."""
    import time
    headers = {"x-apisports-key": API_KEY}

    df = pd.read_csv(CSV_SALIDA, encoding="utf-8-sig")
    candidatos = seleccionar_equipos_desconocidos(df, pd.Timestamp.now(tz="UTC"))
    if not candidatos:
        print("  Sin equipos de ligas no seguidas en los partidos internacionales de las proximas 48h")
        return
    print(f"  Equipos de ligas no seguidas en copas internacionales: {len(candidatos)}")

    cache_team_id = _cargar_cache_team_ids()
    auto_ligas = _cargar_ligas_auto_detectadas()
    fixture_ids_existentes = set(df["fixture_id"].dropna().astype(int))
    filas_nuevas = []
    equipos_procesados = requests_usados = errores = sin_id = ids_corregidos = 0
    ligas_nuevas_agregadas = False

    for equipo in candidatos:
        if equipos_procesados >= N_EQUIPOS_DESCONOCIDOS_MAX:
            print(f"  Limite de {N_EQUIPOS_DESCONOCIDOS_MAX} equipos alcanzado, se completara en la proxima corrida")
            break
        if requests_usados + PEDIDOS_MAX_POR_EQUIPO_DESCONOCIDO > LIMITE_LLAMADAS_EQUIPOS_DESCONOCIDOS:
            print(f"  Limite de {LIMITE_LLAMADAS_EQUIPOS_DESCONOCIDOS} requests alcanzado, se completara en la proxima corrida")
            break
        team_id = _IDS_DE_PARTIDOS.get(equipo)
        if not team_id:
            sin_id += 1
            print(f"  {equipo}: sin team_id del partido en esta corrida, se saltea")
            continue
        en_cache = cache_team_id.get(equipo)
        if en_cache != team_id:
            if en_cache is not None:
                ids_corregidos += 1
                print(f"  {equipo}: team_id corregido {en_cache} -> {team_id} (el del cache era de otro equipo)")
            cache_team_id[equipo] = team_id
        try:
            filas, pedidos, oficiales, ligas_nuevas = completar_historial_equipo(
                team_id, fixture_ids_existentes, auto_ligas, headers)
            requests_usados += pedidos
            filas_nuevas.extend(filas)
            ligas_nuevas_agregadas = ligas_nuevas_agregadas or ligas_nuevas
            print(f"  {equipo}: {len(filas)} partidos nuevos (de sus {oficiales} oficiales mas recientes)")
            equipos_procesados += 1
            time.sleep(0.15)
        except Exception as e:
            errores += 1
            print(f"  ERROR con {equipo}: {e}")

    print(f"  Equipos procesados: {equipos_procesados} | Requests usados: {requests_usados} | Errores: {errores} | "
          f"Sin team_id: {sin_id} | Ids corregidos: {ids_corregidos}")

    _guardar_cache_team_ids(cache_team_id)
    if ligas_nuevas_agregadas:
        _guardar_ligas_auto_detectadas(auto_ligas)
        print(f"  ligas_auto_detectadas.json actualizado ({len(auto_ligas)} ligas en total)")

    if filas_nuevas:
        df_nuevo = pd.DataFrame(filas_nuevas)
        df_actual = pd.read_csv(CSV_SALIDA, encoding="utf-8-sig")
        df_actualizado, _ = fusionar_sin_perder(df_actual, df_nuevo, "equipos desconocidos")
        df_actualizado.to_csv(CSV_SALIDA, index=False, encoding="utf-8-sig")
        print(f"  CSV actualizado con {len(filas_nuevas)} partidos nuevos de equipos desconocidos")


CUOTAS_CACHE_PATH = "cuotas_cache.json"
CASAS_CUOTAS = ("Betano", "1xBet")  # unicas casas relevantes para el
                                     # publico de Colombia/Latinoamerica,
                                     # confirmado en vivo -- ver conversacion
                                     # de diseno del Top3 por edge
DIAS_ADELANTE_CUOTAS = 7
LIMITE_LLAMADAS_CUOTAS = 150  # backstop -- estimado real ~60-100/dia
LIMITE_LLAMADAS_CUOTAS_1X2 = 100  # backstop del pedido explicito de 1X2 (ver
                                    # abajo) -- estimado real ~43-50/dia con
                                    # datos de hoy, presupuesto aparte del
                                    # general para que uno no le coma cuota al
                                    # otro (decision: robustez sobre ahorro,
                                    # ver conversacion de diseno)
BET_ID_MATCH_WINNER = 1  # id del mercado "Match Winner" en la taxonomia de
                          # apuestas de api-football -- NO verificado en vivo
                          # (sin key funcional al momento de escribir esto,
                          # ver diagnostico); por eso el parseo de abajo NO
                          # confia solo en este id, tambien re-chequea
                          # bet["name"] == "Match Winner" como en el mapeo
                          # general -- si el id estuviera mal, en el peor caso
                          # el filtro server-side no hace nada y el chequeo
                          # por nombre sigue filtrando bien de este lado

# Mapea el nombre interno del mercado (igual al que ya usa calcular_top3()
# en el backend) al (nombre del "bet" de la API, valor de la seleccion).
# Solo 1X2 y goles 1.5/2.5/3.5 -- lineas fijas. Corners, tarjetas y tiros
# NO van aca: ofrecen una cuota por CADA linea .5 distinta segun el
# partido, se leen con _extraer_cuotas_linea_variable() de abajo.
# "1X"/"X2"/"Ambos marcan" no tienen mercado equivalente confirmado,
# quedan sin cuota y el fallback los excluye.
MAPEO_MERCADOS_CUOTAS = {
    "Gana local":        ("Match Winner", "Home"),
    "Empate":             ("Match Winner", "Draw"),
    "Gana visitante":    ("Match Winner", "Away"),
    "Over 1.5 goles":    ("Goals Over/Under", "Over 1.5"),
    "Under 1.5 goles":   ("Goals Over/Under", "Under 1.5"),
    "Over 2.5 goles":    ("Goals Over/Under", "Over 2.5"),
    "Under 2.5 goles":   ("Goals Over/Under", "Under 2.5"),
    "Over 3.5 goles":    ("Goals Over/Under", "Over 3.5"),
    "Under 3.5 goles":   ("Goals Over/Under", "Under 3.5"),
}


# Mercados de la API con una cuota por CADA linea que ofrezca la casa
# (nombre del "bet" -> sufijo del nombre interno, mismo que ya usa
# calcular_top3() en el backend: "Over 9.5 corners", "Under 4.5 tarjetas",
# "Over 6.5 tiros al arco", "Over 23.5 tiros totales"). Verificado con
# respuestas reales de /odds (Betano y 1xBet, 2026-09-18): las casas
# devuelven decenas de lineas por mercado, no solo las 2-3 que se
# guardaban antes. Atajadas NO esta: solo existe como apuesta por arquero
# ("Jugador - N"), no como total del partido. Por equipo tampoco.
MERCADOS_LINEA_VARIABLE = {
    "Corners Over Under": "corners",
    "Cards Over/Under":   "tarjetas",
    "Total ShotOnGoal":   "tiros al arco",
    "Total Shots":        "tiros totales",
}
# Solo lineas terminadas en .5: las enteras y de cuarto (8, 8.25, 9.0...)
# tienen "push"/media devolucion y no son comparables con la probabilidad
# Over/Under sin push que calcula el modelo.
_RE_LINEA_OU = re.compile(r"^(Over|Under) (\d+\.5)$")


def _extraer_cuotas_linea_variable(bet):
    """Cuotas de un bet de linea variable -> lista de (mercado_interno, cuota),
    o [] si el bet no es uno de MERCADOS_LINEA_VARIABLE. Funcion pura,
    testeable contra una respuesta guardada sin llamar a la API."""
    sufijo = MERCADOS_LINEA_VARIABLE.get(bet.get("name"))
    if sufijo is None:
        return []
    salida = []
    for v in bet.get("values", []):
        m = _RE_LINEA_OU.match(str(v.get("value", "")).strip())
        if not m:
            continue
        try:
            salida.append((f"{m.group(1)} {m.group(2)} {sufijo}", float(v["odd"])))
        except (TypeError, ValueError, KeyError):
            pass
    return salida


def _actualizar_cuotas_1x2_explicito(df, ligas_a_consultar, headers, temporada):
    """Cuota 1X2 (Gana local/Empate/Gana visitante) pedida de forma EXPLICITA
    y SEPARADA del resto de los mercados -- un pedido por cada combinacion
    real (liga, dia) con al menos un partido NS en la ventana de
    DIAS_ADELANTE_CUOTAS, filtrando por date= y bet=BET_ID_MATCH_WINNER
    directamente en el pedido a la API, en vez de pedir todo el odds de la
    temporada por paginas y filtrar despues.

    Por que existe esto ademas del mecanismo general de abajo: se diagnostico
    con evidencia real (ver conversacion) que ese mecanismo general no filtra
    por fecha en el pedido ni en la respuesta, y trunca en pagina 6 sin
    avisar -- si una liga acumulo mas de 6 paginas de cuotas en la temporada,
    los partidos de hoy pueden quedar afuera sin ningun error visible. Esto
    le pasaba especialmente al 1X2 (Gana local/Empate/Gana visitante), el
    mercado que alimenta las barras de "Partidos de hoy" en el frontend --
    de ahi que se lo saque a un camino propio, mas caro en llamadas (una por
    combinacion liga+dia en vez de por pagina de temporada completa) pero
    apuntando exactamente a lo que hace falta. Decision explicita: robustez
    sobre ahorro de cuota, ver conversacion de diseno.

    Devuelve un dict fixture_id -> {casa -> {"Gana local"/"Empate"/
    "Gana visitante": cuota}} -- una entrada por casa que realmente cotizo,
    sin promediar (ver conversacion de diseno: el frontend elige que casa
    mostrar por partido, con fallback automatico a la otra si la
    preferida no cubre ese partido puntual) -- para que
    actualizar_cuotas_cache() lo mezcle (con prioridad) sobre lo que haya
    encontrado el mecanismo general para esos mismos 3 mercados."""
    import time
    ahora = pd.Timestamp.now(tz="UTC")
    proximos = df[
        (df["estado"] == "NS") &
        (df["fecha_dt"] >= ahora) &
        (df["fecha_dt"] <= ahora + timedelta(days=DIAS_ADELANTE_CUOTAS)) &
        (df["liga"].isin(ligas_a_consultar))
    ].copy()
    if proximos.empty:
        return {}
    proximos["dia"] = proximos["fecha_dt"].dt.date
    combos = proximos.groupby(["dia", "liga"]).size().reset_index(name="n")

    cuotas_1x2 = {}
    llamadas = 0
    for _, fila in combos.iterrows():
        if llamadas >= LIMITE_LLAMADAS_CUOTAS_1X2:
            print(f"  Limite de {LIMITE_LLAMADAS_CUOTAS_1X2} llamadas de 1X2 explicito alcanzado, se completara en la proxima corrida")
            break
        liga_id = ligas_a_consultar[fila["liga"]]
        fecha_str = fila["dia"].isoformat()
        pagina = 1
        total_paginas = 1
        while pagina <= total_paginas:
            if llamadas >= LIMITE_LLAMADAS_CUOTAS_1X2:
                break
            try:
                resp = _get_api(
                    f"{BASE_URL}/odds",
                    headers=headers,
                    params={
                        "league": liga_id,
                        "season": temporada,
                        "date": fecha_str,
                        "bet": BET_ID_MATCH_WINNER,
                        "page": pagina,
                    },
                    timeout=15
                )
                llamadas += 1
                data = resp.json()
                if data.get("errors"):
                    print(f"  ERROR de la API pidiendo 1X2 de {fila['liga']} ({fecha_str}): {data['errors']}")
                    break
                for p in data.get("response", []):
                    fid = p.get("fixture", {}).get("id")
                    if fid is None:
                        continue
                    precios_por_casa = {}  # casa -> {"Gana local"/"Empate"/"Gana visitante": [cuotas]}
                    for bm in p.get("bookmakers", []):
                        casa = bm.get("name")
                        if casa not in CASAS_CUOTAS:
                            continue
                        for bet in bm.get("bets", []):
                            if bet.get("name") != "Match Winner":
                                continue
                            for v in bet.get("values", []):
                                mercado = {"Home": "Gana local", "Draw": "Empate", "Away": "Gana visitante"}.get(v.get("value"))
                                if mercado is None:
                                    continue
                                try:
                                    precios_por_casa.setdefault(casa, {}).setdefault(mercado, []).append(float(v["odd"]))
                                except (TypeError, ValueError):
                                    pass
                    if precios_por_casa:
                        cuotas_1x2[str(fid)] = {
                            casa: {mercado: round(sum(vals) / len(vals), 2) for mercado, vals in mercados.items()}
                            for casa, mercados in precios_por_casa.items()
                        }
                paging = data.get("paging", {})
                total_paginas = paging.get("total", 1)
                pagina += 1
            except Exception as e:
                print(f"  ERROR consultando 1X2 explicito de {fila['liga']} ({fecha_str}): {e}")
                break
            time.sleep(0.1)

    print(f"  cuotas 1X2 explicitas: {len(cuotas_1x2)} partidos con Match Winner real ({llamadas} llamadas, {len(combos)} combinaciones liga+dia)")
    return cuotas_1x2


def _mezclar_cuotas_por_casa(base, nuevo):
    """Merge profundo de {casa: {mercado: cuota}} -- nuevo tiene prioridad
    mercado por mercado, sin pisar la casa entera. Necesario porque el
    1X2 explicito y el mecanismo general de mas abajo pueden aportar
    mercados distintos de la MISMA casa para el mismo partido (ej. el
    general trae "Over 2.5 goles" de Betano, el explicito trae "Gana
    local" de Betano) -- un update() de nivel superior perderia uno de
    los dos."""
    for casa, mercados in nuevo.items():
        base.setdefault(casa, {}).update(mercados)


def _escribir_cuotas_cache(cuotas_cache, path=None):
    """Guarda cuotas_cache.json. Si el resultado nuevo viene VACIO y el
    archivo actual ya tiene datos, NO lo pisa: un cache vacio casi siempre
    significa que todas las consultas fallaron (ej. limite diario de
    api-football, ya paso), no que no haya cuotas, y el cron lo pushea al
    repo. Devuelve True si escribio, False si conservo el anterior."""
    import json
    path = path or CUOTAS_CACHE_PATH
    if not cuotas_cache and os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                if json.load(f):
                    return False
        except (ValueError, OSError):
            pass  # archivo previo ilegible: no hay nada valioso que conservar
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cuotas_cache, f, ensure_ascii=False, indent=2)
    return True


def actualizar_cuotas_cache():
    """Descarga cuotas reales de Betano y 1xBet para los partidos NS de
    los proximos DIAS_ADELANTE_CUOTAS dias, y arma cuotas_cache.json
    indexado por fixture_id -> {casa -> {mercado_interno: cuota}} --
    cuota real de CADA casa por separado, sin promediar. El frontend
    (o calcular_top3()/_calcular_cuotas_1x2() en el backend) elige que
    casa mostrar por partido, con fallback automatico a la otra si la
    preferida no cubre ese partido/mercado puntual -- ver conversacion
    de diseno (antes se guardaba un promedio combinado; se descarto
    porque el rediseño de la pantalla necesita poder mostrar y elegir
    la casa real, no un numero en el que no se puede apostar).

    Corre como ultimo paso del cron. El backend lee este archivo local
    (calcular_top3() en futbol_service.py) -- nunca llama a la API de
    cuotas en vivo por request de usuario, mismo patron que
    elo_ratings.json/ligas_auto_detectadas.json."""
    import json
    import time
    headers = {"x-apisports-key": API_KEY}

    df = pd.read_csv(CSV_SALIDA, encoding="utf-8-sig")
    df["fecha_dt"] = pd.to_datetime(df["fecha"], errors="coerce", utc=True)
    ahora = pd.Timestamp.now(tz="UTC")
    proximos = df[
        (df["estado"] == "NS") &
        (df["fecha_dt"] >= ahora) &
        (df["fecha_dt"] <= ahora + timedelta(days=DIAS_ADELANTE_CUOTAS))
    ]
    if proximos.empty:
        print("  Sin partidos NS proximos para buscar cuotas")
        return

    id_por_liga = {comp["liga"]: comp["id"] for comp in LIGAS}
    id_por_liga.update({v: int(k) for k, v in _cargar_ligas_auto_detectadas().items()})

    ligas_a_consultar = {}
    for liga in proximos["liga"].unique():
        liga_id = id_por_liga.get(liga)
        if liga_id:
            ligas_a_consultar[liga] = liga_id

    if not ligas_a_consultar:
        print("  Ninguna de las ligas con partidos proximos tiene id de API conocido")
        return

    hoy = datetime.now().date()
    temporada = hoy.year if hoy.month >= 8 else hoy.year - 1

    cuotas_cache = {}
    llamadas = 0
    for liga_nombre, liga_id in ligas_a_consultar.items():
        if llamadas >= LIMITE_LLAMADAS_CUOTAS:
            print(f"  Limite de {LIMITE_LLAMADAS_CUOTAS} llamadas alcanzado, se completara en la proxima corrida")
            break
        pagina = 1
        total_paginas = 1
        while pagina <= total_paginas and pagina <= 6:
            if llamadas >= LIMITE_LLAMADAS_CUOTAS:
                break
            try:
                resp = _get_api(
                    f"{BASE_URL}/odds",
                    headers=headers,
                    params={"league": liga_id, "season": temporada, "page": pagina},
                    timeout=15
                )
                llamadas += 1
                data = resp.json()
                for p in data.get("response", []):
                    fid = p.get("fixture", {}).get("id")
                    if fid is None:
                        continue
                    precios_por_casa = {}  # casa -> mercado_interno -> [cuotas]
                    for bm in p.get("bookmakers", []):
                        casa = bm.get("name")
                        if casa not in CASAS_CUOTAS:
                            continue
                        for bet in bm.get("bets", []):
                            for mercado_interno, odd in _extraer_cuotas_linea_variable(bet):
                                precios_por_casa.setdefault(casa, {}).setdefault(mercado_interno, []).append(odd)
                            for mercado_interno, (bet_nombre, valor) in MAPEO_MERCADOS_CUOTAS.items():
                                if bet.get("name") != bet_nombre:
                                    continue
                                for v in bet.get("values", []):
                                    if v.get("value") == valor:
                                        try:
                                            precios_por_casa.setdefault(casa, {}).setdefault(mercado_interno, []).append(float(v["odd"]))
                                        except (TypeError, ValueError):
                                            pass
                    if precios_por_casa:
                        cuotas_cache[str(fid)] = {
                            casa: {m: round(sum(vals) / len(vals), 2) for m, vals in mercados.items()}
                            for casa, mercados in precios_por_casa.items()
                        }
                paging = data.get("paging", {})
                total_paginas = paging.get("total", 1)
                pagina += 1
            except Exception as e:
                print(f"  ERROR consultando cuotas de {liga_nombre}: {e}")
                break
            time.sleep(0.1)

    cuotas_1x2 = _actualizar_cuotas_1x2_explicito(df, ligas_a_consultar, headers, temporada)
    for fid, valores_por_casa in cuotas_1x2.items():
        _mezclar_cuotas_por_casa(cuotas_cache.setdefault(fid, {}), valores_por_casa)

    if not _escribir_cuotas_cache(cuotas_cache):
        print("  ADVERTENCIA: no se obtuvo ninguna cuota real (posible limite diario de la API o error de red) -- "
              f"se CONSERVA el {CUOTAS_CACHE_PATH} anterior en vez de pisarlo con un cache vacio")
        return
    print(f"  cuotas_cache.json actualizado: {len(cuotas_cache)} partidos con cuota real ({llamadas} llamadas generales + 1X2 explicito arriba, {len(ligas_a_consultar)} ligas)")


JUGADORES_PARTIDOS_CSV = "jugadores_partidos.csv"
LIMITE_LLAMADAS_JUGADORES = 250  # backstop propio, no compite con el resto
                                  # del cron -- estimado real 70-220
                                  # partidos terminados/dia (medido en vivo
                                  # sobre 14 dias de futbol_partidos.csv)


def _parsear_jugadores_fixture(response, fixture_id, liga, fecha, home_id, home_name, away_id, away_name):
    """Convierte la respuesta de fixtures/players en filas para
    jugadores_partidos.csv. Matchea por team.id contra home_id/away_id
    (resueltos via cache_team_ids.json por el caller) en vez de asumir
    que el array viene siempre en orden local/visitante -- ese orden no
    esta documentado como garantizado por la API.

    Descarta jugadores con minutos None o 0: sin minutos jugados el
    resto de las stats vienen todas null, no hay dato real que loguear
    (mismo criterio que el resto del pipeline: no inventar una fila con
    puros null)."""
    filas = []
    if home_id is None or away_id is None:
        return filas

    equipos_por_id = {eq.get("team", {}).get("id"): eq for eq in response}
    if home_id not in equipos_por_id or away_id not in equipos_por_id:
        return filas

    mapa_condicion = {
        home_id: ("local", home_name, away_name),
        away_id: ("visitante", away_name, home_name),
    }

    for team_id, (condicion, nombre_equipo, nombre_rival) in mapa_condicion.items():
        eq = equipos_por_id[team_id]
        for j in eq.get("players", []):
            info = j.get("player", {})
            player_id = info.get("id")
            if not player_id:
                # La API a veces no devuelve player.id para jugadores de
                # perfil bajo (suplentes de ligas menores) aunque si trae
                # sus stats del partido -- sin id no hay forma de
                # identificarlo de forma estable entre partidos (name
                # matching es justo lo que se queria evitar, ver
                # conversacion de diseno), asi que se descarta la fila en
                # vez de guardar un id=0 falso que mezclaria jugadores
                # reales distintos bajo la misma clave.
                continue
            stats_list = j.get("statistics", [])
            if not stats_list:
                continue
            stats = stats_list[0]
            games = stats.get("games", {}) or {}
            minutos = games.get("minutes")
            if not minutos:
                continue
            shots = stats.get("shots", {}) or {}
            goals = stats.get("goals", {}) or {}
            cards = stats.get("cards", {}) or {}
            passes = stats.get("passes", {}) or {}
            tackles = stats.get("tackles", {}) or {}
            duels = stats.get("duels", {}) or {}
            dribbles = stats.get("dribbles", {}) or {}
            fouls = stats.get("fouls", {}) or {}
            penalty = stats.get("penalty", {}) or {}
            filas.append({
                "fixture_id":         fixture_id,
                "player_id":          info.get("id"),
                "jugador":            info.get("name"),
                "equipo":             nombre_equipo,
                "rival":              nombre_rival,
                "liga":               liga,
                "fecha":              fecha,
                "condicion":          condicion,
                "posicion":           games.get("position"),
                "titular":            not bool(games.get("substitute")),
                "minutos":            minutos,
                "goles":              goals.get("total"),
                "asistencias":        goals.get("assists"),
                "tiros_arco":         shots.get("on"),
                "tiros_total":        shots.get("total"),
                "tarjetas_amarillas": cards.get("yellow"),
                "tarjetas_rojas":     cards.get("red"),
                # 28/11/2026: el resto de lo que ya trae la misma respuesta
                # (sin pedidos extra), para mercados de jugador futuros
                # (faltas, tarjetas, pases, arqueros). Las filas viejas
                # quedan con estas columnas vacias.
                "rating":             games.get("rating"),
                "capitan":            bool(games.get("captain")),
                "fuera_de_juego":     stats.get("offsides"),
                "pases_total":        passes.get("total"),
                "pases_clave":        passes.get("key"),
                "pases_precision":    passes.get("accuracy"),
                "entradas":           tackles.get("total"),
                "bloqueos":           tackles.get("blocks"),
                "intercepciones":     tackles.get("interceptions"),
                "duelos_total":       duels.get("total"),
                "duelos_ganados":     duels.get("won"),
                "regates_intentos":   dribbles.get("attempts"),
                "regates_exitosos":   dribbles.get("success"),
                "faltas_cometidas":   fouls.get("committed"),
                "faltas_recibidas":   fouls.get("drawn"),
                "atajadas":           goals.get("saves"),
                "goles_recibidos":    goals.get("conceded"),
                "penales_marcados":   penalty.get("scored"),
                "penales_fallados":   penalty.get("missed"),
                "penales_atajados":   penalty.get("saved"),
                "penales_provocados": penalty.get("won"),
                "penales_cometidos":  penalty.get("commited"),
            })
    return filas


def actualizar_jugadores_partidos(df_antes, df_despues):
    """Recolecta stats de jugador por partido (fixtures/players, 1
    llamada trae ambos planteles) para los fixtures que pasaron a
    FT/AET/PEN EN ESTA CORRIDA -- comparando estado antes/despues de
    descargar_y_guardar_csv(), no barriendo todo el CSV de nuevo cada
    dia. Resumible sin checkpoint aparte: un fixture_id ya presente en
    jugadores_partidos.csv se salta solo, asi que si el limite de
    llamadas corta a mitad de camino, la proxima corrida retoma justo
    donde quedo.

    Corre como ultimo paso del cron, despues de cuotas -- mismo patron
    que el resto de los pasos opcionales (nunca bloquea el resto del
    pipeline si falla, ver el try/except del caller)."""
    import time

    if df_antes is None or df_antes.empty:
        estados_antes = {}
    else:
        estados_antes = df_antes.set_index("fixture_id")["estado"].to_dict()

    ESTADOS_TERMINADOS = ("FT", "AET", "PEN")
    # Una fila sin fixture_id (hay una de MLS de 2025-03-29) no se puede
    # pedir y nunca matchea en estados_antes: sin este filtro contaba
    # siempre como recien terminada, iba primera por vieja y el
    # int(NaN) cortaba el paso entero antes del primer pedido.
    recien_terminados = df_despues[
        df_despues["fixture_id"].notna() &
        df_despues["estado"].isin(ESTADOS_TERMINADOS) &
        df_despues["fixture_id"].apply(lambda fid: estados_antes.get(fid) not in ESTADOS_TERMINADOS)
    ]

    if recien_terminados.empty:
        print("  Sin partidos nuevos terminados para jugadores_partidos.csv")
        return

    ya_procesados = set()
    if os.path.exists(JUGADORES_PARTIDOS_CSV):
        try:
            ya_procesados = set(pd.read_csv(JUGADORES_PARTIDOS_CSV, usecols=["fixture_id"])["fixture_id"].unique())
        except Exception:
            pass

    pendientes = recien_terminados[~recien_terminados["fixture_id"].isin(ya_procesados)]
    if pendientes.empty:
        print("  Todos los partidos recien terminados ya tienen jugadores_partidos.csv")
        return

    cache_ids = _cargar_cache_team_ids()

    filas_nuevas = []
    llamadas = 0
    partidos_con_datos = 0
    for _, row in pendientes.iterrows():
        if llamadas >= LIMITE_LLAMADAS_JUGADORES:
            print(f"  Limite de {LIMITE_LLAMADAS_JUGADORES} llamadas de jugadores alcanzado, se completara en la proxima corrida")
            break
        fid = int(row["fixture_id"])
        home_id = cache_ids.get(row["equipo_local"])
        away_id = cache_ids.get(row["equipo_visitante"])
        data = api_get("fixtures/players", params={"fixture": fid})
        llamadas += 1
        response = data.get("response", [])
        if response:
            filas = _parsear_jugadores_fixture(
                response, fid, row["liga"], row["fecha"],
                home_id, row["equipo_local"], away_id, row["equipo_visitante"],
            )
            if filas:
                partidos_con_datos += 1
            filas_nuevas.extend(filas)
        time.sleep(0.1)

    if filas_nuevas:
        df_nuevo = pd.DataFrame(filas_nuevas)
        if os.path.exists(JUGADORES_PARTIDOS_CSV):
            df_actual = pd.read_csv(JUGADORES_PARTIDOS_CSV)
            df_combinado = pd.concat([df_actual, df_nuevo], ignore_index=True)
        else:
            df_combinado = df_nuevo
        df_combinado = df_combinado.drop_duplicates(subset=["fixture_id", "player_id"], keep="last")
        df_combinado.to_csv(JUGADORES_PARTIDOS_CSV, index=False, encoding="utf-8-sig")

    print(f"  jugadores_partidos.csv actualizado: {len(filas_nuevas)} filas nuevas de {partidos_con_datos}/{llamadas} partidos consultados con datos")


def descargar_y_guardar_csv(dias_adelante=4, descarga_inicial=False, incluir_h2h=True):
    hoy               = datetime.now().date()
    date_to           = (hoy + timedelta(days=dias_adelante)).isoformat()
    temporada_europea = hoy.year if hoy.month >= 8 else hoy.year - 1
    filas             = []
    total_ligas       = len(LIGAS)

    _paso("fixtures por liga")
    fixtures_descargados = []
    for i, comp in enumerate(LIGAS, 1):
        liga_nombre = comp["liga"]
        temporada   = comp["temporada"] if comp["temporada"] else temporada_europea

        if descarga_inicial:
            date_from = comp["inicio"]
        else:
            ultima = obtener_ultima_fecha_liga(liga_nombre)
            if ultima:
                try:
                    desde_dt = datetime.fromisoformat(ultima).date() - timedelta(days=2)
                except Exception:
                    desde_dt = hoy - timedelta(days=7)
                date_from = max(desde_dt.isoformat(), comp["inicio"]) if comp.get("inicio") else desde_dt.isoformat()
            else:
                date_from = comp.get("inicio") or (hoy - timedelta(days=7)).isoformat()

        print(f"[{i}/{total_ligas}] Descargando: {liga_nombre} ({temporada})...")

        try:
            data     = api_get("fixtures", params={
                "league": comp["id"],
                "season": temporada,
                "from":   date_from,
                "to":     date_to
            })
            partidos = data.get("response", [])
            print(f"  {len(partidos)} partidos encontrados")
            fixtures_descargados.extend(partidos)

            for fixture in partidos:
                estado = fixture.get("fixture", {}).get("status", {}).get("short", "")
                if estado in ESTADOS_GUARDAR:
                    filas.append(construir_fila(fixture, liga_nombre, pedir_formacion=True))

        except Exception as e:
            print(f"  Error en {liga_nombre}: {e}")
            continue

    if not filas:
        print("No se descargaron datos.")
        return

    # team_id de cada equipo, tal como viene en sus partidos: el H2H de los
    # proximos dias (actualizar_h2h_desactualizado) lo encuentra en el
    # cache sin buscar por nombre, tambien para equipos fuera de nivel 1.
    cache_ids = _cargar_cache_team_ids()
    nuevos_ids, conflictos_ids = registrar_team_ids_de_fixtures(fixtures_descargados, cache_ids)
    _guardar_cache_team_ids(cache_ids)
    print(f"\nteam_id desde los partidos descargados: {nuevos_ids} nuevos, "
          f"{len(conflictos_ids)} distintos del cache (no se pisan)")
    for nombre, (viejo, nuevo) in list(conflictos_ids.items())[:10]:
        print(f"  CONFLICTO team_id {nombre}: cache={viejo} partido={nuevo}")

    df_nuevo = pd.DataFrame(filas)
    df_nuevo = df_nuevo.drop_duplicates(subset=["fixture_id"])

    try:
        df_existente = pd.read_csv(CSV_SALIDA)
        df_antes_jugadores = df_existente.copy()
        df_combined, _ = fusionar_sin_perder(df_existente, df_nuevo, "descarga diaria")
    except FileNotFoundError:
        df_antes_jugadores = pd.DataFrame(columns=["fixture_id", "estado"])
        df_combined = df_nuevo

    df_combined = df_combined.sort_values(["fecha", "liga"]).reset_index(drop=True)
    df_combined.to_csv(CSV_SALIDA, index=False, encoding="utf-8-sig")

    print(f"\n[OK] CSV actualizado: {CSV_SALIDA}")
    print(f"Partidos nuevos: {len(df_nuevo)}")
    print(f"Partidos totales: {len(df_combined)}")

    if incluir_h2h:
        _paso("resincronizar NS")
        print("\nResincronizando partidos NS con horario ya pasado...")
        try:
            resincronizar_resultados_ns()
            # Se relee del disco: resincronizar_resultados_ns() puede haber
            # actualizado estado/goles/stats de filas ya presentes en
            # df_combined, y tanto el H2H como el backfill de equipos
            # desconocidos deben trabajar con esos datos frescos, no con
            # la version en memoria de antes del resync.
            df_combined = pd.read_csv(CSV_SALIDA, encoding="utf-8-sig")
        except Exception as e:
            print(f"  Error resincronizando resultados NS: {e}")

        _paso("H2H")
        print(f"\nCompletando H2H de los partidos de los proximos {DIAS_VENTANA_H2H} dias...")
        try:
            actualizar_h2h_desactualizado(df_combined)
        except Exception as e:
            print(f"  Error revisando H2H desactualizado: {e}")

        _paso("equipos desconocidos")
        print("\nRevisando equipos desconocidos en copas internacionales (Champions/Europa/Conference/Libertadores/Sudamericana)...")
        try:
            backfillear_equipos_desconocidos_internacionales()
        except Exception as e:
            print(f"  Error revisando equipos desconocidos: {e}")

        _paso("cuotas")
        print("\nActualizando cuotas_cache.json (Betano/1xBet, Top3 por edge)...")
        try:
            actualizar_cuotas_cache()
        except Exception as e:
            print(f"  Error actualizando cuotas: {e}")

        _paso("jugadores")
        print("\nActualizando jugadores_partidos.csv (stats por partido de partidos recien terminados)...")
        try:
            actualizar_jugadores_partidos(df_antes_jugadores, df_combined)
        except Exception as e:
            print(f"  Error actualizando jugadores_partidos.csv: {e}")


if __name__ == "__main__":
    try:
        descargar_y_guardar_csv()
    finally:
        _imprimir_resumen_pedidos()
