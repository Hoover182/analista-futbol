# Sistema de picks v2 (desde el 06/12/2026)

Sale del informe "Cómo ganan los apostadores profesionales" (05/12/2026): no se apuesta porque
nuestro modelo diga algo, se apuesta cuando **Betano paga más que la cuota justa del mercado**.

## Reglas
- Todos los mercados de Betano que trae api-football (54): 1X2, doble oportunidad, empate no va, handicaps,
  goles, totales de equipo, primer y segundo tiempo, corners, tarjetas, resultado exacto, etc.
- Probabilidad justa (`referencia.py`), en 3 niveles:
  1. **Pinnacle directo**, mismo mercado y línea, sin margen (método power): valor >= 2%.
  2. **Derivado de Pinnacle**: distribución de marcadores Dixon-Coles ajustada a su 1X2 y total de goles
     (partido o primer tiempo): valor >= 3%.
  3. **Consenso** de las otras casas (sin Betano, 2 o más): valor >= 4%.
  - Más de 10% de valor: se descarta (suele ser error o reglas distintas).
- Corners y tarjetas: además tienen que tener valor contra el consenso (cada casa cuenta distinto).
- Cuota de Betano entre 1,40 y 3,50.
- Afuera: finales, vueltas, eliminatorias, playoffs, descenso/ascenso, copas y equipos con menos de 10 partidos.
- Un pick por partido, máximo 3 por día, 1 unidad fija (1% de la banca). Sin combinadas ni escaleras.
- Se corre el mismo día, cerca del partido: `python picks_v2/buscar_picks.py --registrar` (`--todos` muestra todo lo que tiene valor).
- Días sin picks son normales.

## Jugadores
api-football no trae cuotas de jugadores de Betano (solo de Bet365), así que no se pueden comparar solos.
Siguiente paso: modelo de jugador (gol, tiro al arco y 2+ tiros pasaron el backtest con alineación) más la
cuota de Betano cargada a mano.

## Medición
- `cuotas_cierre.py` (workflow diario 11:40 UTC) guarda las cuotas de cierre en `cierres/`; para los partidos con
  pick guarda todas las casas y mercados en `cierres/completos/`.
- `python picks_v2/medir_clv.py` compara cada pick con su precio justo de cierre (CLV) y lo liquida
  (`liquidar.py`: handicaps de cuarto, corners, tarjetas, primer y segundo tiempo).
- Se evalúa a los 100 picks: CLV medio positivo = hay ventaja; negativo = no, aunque el saldo vaya bien.

## Por qué (estudio del 06/12, scripts en `estudio/`)
Partidos de liga del 26/08 al 05/12/2026 (2.455, equipos con 10 o más partidos), cuota de Betano de 1 a 3 días
antes. Prueba: 16/10 a 05/12.

| Probabilidades 1X2 | Brier (menor = mejor) |
|---|---|
| Modelo solo | 0,6029 |
| Betano sin margen | 0,5708 |
| Mezcla (Benter) | 0,5704 |

La mezcla estimada le da peso ~0 al modelo: en 1X2 el modelo no agrega información sobre la cuota.

| Estrategia (1 u fija) | Apuestas | Acierto | ROI | CLV |
|---|---|---|---|---|
| Todo lo que el modelo ve con valor | 1.900 | 22% | -15,4% (IC95 -24; -8) | -10,7% |
| Regla del guion (prob >= 60%, cuota >= 1,40) | 19 | 58% | +1,3% (IC95 -38; +42) | s/d |
| Valor 2-10% + sin decisivos (modelo) | 437 | 30% | -3,3% (IC95 -18; +11) | -8,0% |

Margen de Betano contra la cuota justa de Pinnacle (29/11-05/12, 1.844 partidos): 9,3% en promedio.
Betano pagó más que lo justo en el 4% de las opciones (valor esperado +2,7%); una semana no alcanza para ver si se cobra.
