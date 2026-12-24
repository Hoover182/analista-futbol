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
