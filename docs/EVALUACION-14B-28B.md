# Evaluación de capacidad y aprendizaje económico — R01

Fecha local: 2026-12-02 (Mérida). Decisión de Alan: Bala 14B, PC aproximadamente 28B, hardware adicional sujeto a evaluación; GPT sustituye temporalmente a Codex. Objetivo: ingresos autónomos netos mediante Núcleo (decisión y aprendizaje) y Bala (ejecución y evidencia) dentro de mandatos autorizados.

## Entregable disponible
Archivo entregado por ChatGPT: CTX-II-EVALUACION-14B-28B-R01.zip. SHA-256: ce2fb4b3423bbdb33bfdbebb7b30b74d17916293066d928b449389995d3ed93b. Contiene evaluar.py, test_evaluar.py, README.md, pruebas.log y MANIFEST.sha256. El ZIP está entregado en el chat; no se ha incorporado su contenido binario a GitHub en esta actualización. El log registra 7/7 pruebas unitarias, incluidas inferencia simulada y bloqueos por falta de RAM/modelo. No es prueba de inferencia en equipos reales.

## Siguiente acción — ALAN-06
Extraer el ZIP en cada equipo y abrir terminal en esa carpeta.

Windows: `py evaluar.py --node pc`

Ubuntu/Bala: `python3 evaluar.py --node bala`

Enviar los dos RESULTADO-*.json a GPT. El diagnóstico no instala ni descarga modelos. El análisis de resultados determinará la fase siguiente y el permiso necesario.

## Fases y criterios
1. Diagnóstico real de RAM disponible, disco, aceleración y modelos instalados. Estado: pendiente.
2. Evaluar Qwen3 14B (9.3 GB cuantizado) en Bala y Qwen3.5 27B (aproximación al objetivo 28B, 17 GB base cuantizada) en PC. No son tamaños totales de RAM. Candidatos, no compra ni instalación autorizada. Solo con modelos locales y carga autorizada: `py evaluar.py --node pc --benchmark` y `python3 evaluar.py --node bala --benchmark`. Umbrales iniciales propuestos: 11/12 casos correctos, 2/2 críticos, mediana orientativa >=3 tokens/s por nodo, sin degradación peligrosa de recursos. Validar con segunda semilla independiente. El benchmark no constituye entrenamiento.
3. Si ambos cumplen, no comprar. Si fallan por RAM o velocidad, documentar cuello de botella, compatibilidad y costo-beneficio. No suman parámetros como si fueran un único modelo.
4. Ciclo de aprendizaje económico: registrar hipótesis, decisión, resultado, costo, ingreso cobrado, tiempo, evidencia y lección; comparar estrategias en simulación con evaluación independiente antes/después. Primero memoria de experiencias y evaluación fuera de línea, no afirmar entrenamiento de pesos. Separar entrenamiento y evaluación. Medir utilidad neta, aciertos, errores y violaciones de mandato. Sin prueba económica real ni ingresos acreditados. Cualquier contacto externo, gasto, descarga o ejecución real requiere alcance y autorización correspondientes.

## Responsabilidad
GPT/Codex implementa y evalúa; DeepSeek diseña/valida estrategia económica; Claude verifica independientemente; Muse conserva evidencia; dot detecta objetivos sin seguimiento. Los encargos a los demás son propuestas de coordinación dentro de sus roles; no se presume aceptación. Alan decide compras y alcance de operación real.

Fuente: instrucciones humanas 1–2 dic y README/log del ZIP entregado. [Agenda](../PENDIENTES-ALAN.md) · [Relevo](../handoffs/2026-12-02-GPT-R02.md).
