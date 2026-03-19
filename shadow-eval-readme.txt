Evaluación ex-post robustecida para shadow mode:
- good_block si el setup combina RR suficiente, score aceptable y señales mínimas
- bad_block si el setup tiene RR débil o patrón inestable según trigger type y volatilidad
- neutral si el caso es mixto o tiene datos insuficientes
- manejo explícito de calidad de datos: complete partial sparse
- métricas incluidas: MFE, MAE, rewardRisk, tpDistancePct, slDistancePct, expectedDirection
- evaluación temporal incluida: projectedOutcome, projectedExit, projectedHit, horizonBars
- segmentación incluida: por triggerType, por símbolo, por calidad de datos y por temporal outcome
- artefacto persistido: management/shadow-evaluation.json
