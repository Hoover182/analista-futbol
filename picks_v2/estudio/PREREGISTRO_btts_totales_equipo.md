# Pre-registro: "ambos marcan" de Pinnacle con totales por equipo (24/12/2026)

Escrito y commiteado ANTES de correr el backtest.

## Problema
`referencia.distribucion()` ajusta la distribución de marcadores (Dixon-Coles) solo al 1X2 y al total de goles de
Pinnacle. Pinnacle no cotiza "ambos marcan", así que su precio justo sale de esa distribución (nivel `pinnacle_marcador`),
aunque Pinnacle cotice el total de goles de cada equipo ("Total - Home"/"Total - Away"), que habla directo de si cada uno
marca. Caso Porto - Nacional (28/12): el derivado daba ambos marcan NO con +4 % de valor a 1,50; la línea directa de
Pinnacle de Nacional (Over 0,5 a 2,40/1,57) implica que Nacional marca 39,5 %, es decir NO ~63 %, justo ~1,58: sin valor.

## Cambio (variante B)
B = A + los Over x.5 sin margen de "Total - Home" y "Total - Away" de Pinnacle entran al ajuste por mínimos cuadrados con el
mismo peso que el 1X2 y el total. Mismo umbral de ajuste (error < 1e-3); si B no ajusta, se usa A.
A = la versión actual (solo 1X2 + total).

## Datos
Partidos del 13/12 al 23/12/2026 con cierre de Pinnacle en el cron (`cierres/`, 1X2 y total) y totales por equipo de Pinnacle
en `analisis_probabilidades/cierres_extra/` (misma ventana). Resultado a 90' (goles_90_local/visitante; si faltan, goles_*).
Se usan solo los partidos donde existen las dos fuentes y el partido terminó (FT/AET/PEN).
Es la única evaluación: no se cambia nada después de ver el resultado.

## Medida y criterio
Brier de P(ambos marcan) contra el resultado, por partido. d = Brier(A) − Brier(B) (positivo = B mejor).
IC90 por bootstrap por partido (2000 remuestreos, semilla 2026).
- **B entra** si la media de d ≥ 0 y el límite inferior del IC90 > −0,002 (no peor que A; el cambio se justifica por usar
  un precio directo de Pinnacle, no por ganar en una muestra chica).
- **B no entra** si la media de d < 0 o el límite inferior ≤ −0,002.
Informativo (no decide): log loss, cuánto cambia P(ambos marcan) en promedio, cuántos casos cambian de lado contra la cuota
de Betano, y el caso Porto - Nacional.

Si B entra: se cambia `referencia.py` en esta rama (`fix/btts-pinnacle-totales`); llevarlo a main pide el sí de Hoover.

## Resultado (24/12/2026, después del commit 9f6561f)
280 partidos (13-23/12) con 1X2, total y totales por equipo de Pinnacle al cierre y resultado.
- Brier A 0,24077 vs B 0,24100: d = −0,00023, IC90 [−0,00082; +0,00033]. **B NO ENTRA** (media < 0).
- Log loss A 0,6744 vs B 0,6749. B ajustó distinto de A en 173 partidos; en esos tampoco mejora (0,2319 vs 0,2323).
  Cambio medio de P(ambos marcan) 0,25 puntos (máx. 7,3). No cambia de lado ningún caso contra la cuota de Betano (80 con cuota).
- Porto - Nacional: B no ajusta con el error < 1e-3 (un Dixon-Coles de 3 parámetros no concilia Porto a 1,10 con Nacional
  marcando 38,7 % según su línea directa) y vuelve a A: ambos marcan NO 69,3 % (justo 1,44). La línea directa de Nacional
  implica NO ≈ 63 %. La diferencia es real, pero esta variante no la arregla.
- Informativo: ambos marcan salió 59,6 % y los dos precios prometían ~53,6 % (muestra chica, un solo período).
Queda la versión A en `referencia.py` (TOTALES_EQUIPO = None). Otra idea (ambos marcan directo de las dos líneas de equipo
con una corrección por dependencia) pide pre-registro nuevo y partidos posteriores al 23/12.
