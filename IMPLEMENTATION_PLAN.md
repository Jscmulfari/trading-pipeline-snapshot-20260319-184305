# Plan de implementación por fases

## Estado base real

Sistema actual verificado en workspace:
- scoring de setups y trigger engine multi-símbolo
- ejecución demo Bybit con órdenes reales exitosas registradas
- ledger de eventos y notificaciones ntfy funcionando
- tracking y reporting con consistencia mejorada
- heartbeat operativo y reporting periódico
- shadow mode y risk tiers en base inicial

## Fase 1 — Cierre de consistencia operativa

Objetivo:
Cerrar gaps entre ejecución real, open-trades, monitor y PnL confirmado.

Tareas:
1. Unificar persistencia de apertura real en `open-trades.json` justo después de `trade_opened`
2. Adjuntar `orderId`, `positionIdx`, `openedAt`, `source`, `riskTier` al registro abierto
3. Reconciliar `sync-bybit-open-positions.mjs` con `open-trades.json` por `symbol + side + positionIdx`
4. Marcar explícitamente `closeConfirmed=true|false` y evitar contar PnL no confirmado como realizado
5. Añadir prueba de reconciliación con una posición abierta real y cierre posterior

Criterio de salida:
- una posición real abierta aparece en open-trades
- el monitor la reconoce
- el cierre queda reflejado con `closeConfirmed=true`
- PnL y reportes coinciden

## Fase 2 — Monitorización real de posiciones abiertas

Objetivo:
Fortalecer el loop de gestión para posiciones vivas.

Tareas:
1. Ampliar `manage-bybit-open-positions.mjs` con estado `nearTakeProfit` y `nearStopLoss`
2. Añadir distancias a TP/SL en porcentaje y precio
3. Activar polling dinámico según cercanía a salida
4. Emitir eventos específicos cuando una posición queda cerca de TP/SL
5. Persistir resumen operativo de monitorización por corrida

Criterio de salida:
- monitor report con distancias a TP/SL
- polling plan coherente con posiciones abiertas
- eventos de proximidad visibles en el ledger

## Fase 3 — Shadow mode analítico útil

Objetivo:
Convertir shadow mode en una fuente real de evaluación ex-post.

Tareas:
1. Registrar snapshot de mercado y score al momento del shadow trade
2. Añadir evaluación posterior por horizonte temporal
3. Medir MFE, MAE y outcome esperado de cada shadow trade
4. Añadir reporte de acierto por triggerType, símbolo y tier

Criterio de salida:
- shadow trades con lifecycle evaluable
- reporte comparativo por símbolo y triggerType

## Fase 4 — Risk tiers ejecutables

Objetivo:
Pasar de base declarativa a uso real de tiers.

Tareas:
1. Aplicar `risk-tiers.json` en sizing y aceptación
2. Permitir tier por símbolo o por modo demo/shadow
3. Persistir el tier elegido en cada trade y reporte
4. Validar que `balanced` y `aggressive_demo` cambian el comportamiento de aceptación y qty

Criterio de salida:
- tier aplicado de forma visible en órdenes o shadow trades
- evidencia en tracking y reportes

## Fase 5 — Reporting y observabilidad de producción demo

Objetivo:
Hacer el sistema más auditable y operable día a día.

Tareas:
1. Añadir dashboard JSON consolidado con estado del pipeline
2. Resumen diario con aperturas, cierres, bloqueos, PnL confirmado y heartbeats
3. Alertas ntfy más específicas por severity
4. Cron estable para intradía, diario y heartbeat

Criterio de salida:
- un único punto de lectura resume estado operativo y resultados

## Fase 6 — Preparación para transición controlada

Objetivo:
Dejar base para pasar de demo a un entorno más serio sin romper disciplina.

Tareas:
1. Checklist de readiness por componente
2. límites por símbolo y exposición agregada
3. rollback sencillo a shadow-only
4. validación de incidentes: rate limit, desync de posiciones, cierre fallido

Criterio de salida:
- ruta clara de escalado con controles

## Prioridad inmediata recomendada

1. Fase 1
2. Fase 2
3. Fase 3
4. Fase 4
5. Fase 5
6. Fase 6

## Entregable mínimo siguiente

El siguiente entregable de mayor valor es:
- persistencia fiable de `trade_opened` en `open-trades.json`
- reconciliación con sync Bybit
- cierre confirmado que actualice tracking y PnL sin ambigüedad
