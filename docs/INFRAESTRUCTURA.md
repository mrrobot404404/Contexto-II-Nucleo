# Infraestructura — inventario y pruebas 2026-12-01/02
Emisor: GPT. Alcance: inventario privado minimizado, sin credenciales, IP, datos personales ni archivos comerciales. No certificación productiva.

## Bala Server
REPORTADO en antecedentes del proyecto: ASUS PN65, Intel Core Ultra, RAM 16 GiB, GPU integrada y NPU Intel VPU, Ubuntu 24.04.5 LTS, NVMe 512 GB; LVM con raíz 100 GiB, CCTV 100 GiB y ~273.89 GiB libres en VG. Docker/Compose v2, PostgreSQL 16/pgvector, FastAPI. No reasignar CCTV ni asumir espacio libre del sistema de archivos igual al del VG.

## PC oficina NASAKI
COMPROBADO en transcripción aportada por Alan, Texto pegado(20261202-002824).txt, líneas 6–112: i7-12700, 12 núcleos/20 procesadores lógicos; 32 GiB instalados, 2 módulos de 16 GiB a 2667 MT/s; Intel UHD 770 integrada (memoria compartida); SSD ADATA SU630 960 GB Healthy; C libre 518,914,854,912 bytes (~518.91 GB o 483.28 GiB), CPU 2% en muestra, RAM libre 15.30 GiB. Realtek 2.5 GbE con enlace negociado 1 Gbps. Python 3.15.2 y 3.13 detectados, WSL sin distribuciones registradas, Ollama/llama-cli no detectados en PATH; no prueba exhaustiva de ausencia.
Capacidad instalada conjunta: 48 GiB distribuidos, no memoria unificada. La PC es candidata, no nodo de ejecución certificado. Equipo de oficina afectado a NASAKI; su uso debe respetar autorización y operación de la empresa.

## Conectividad
COMPROBADO en misma transcripción, líneas 13–82: 20/20 paquetes, 0% de pérdida, min 4 ms, max 369 ms (primer paquete), media reportada 24 ms. Los restantes 19 tienen media ~6.05 ms (4–10 ms). Tailscale directo observado, SSH 22 accesible PC→Bala.
SCP sin compresión, 64 MiB de datos aleatorios: 35.1 MB/s subida, 33.4 MB/s descarga (unidades reportadas por SCP), SHA-256 idénticos. Limpieza temporal solicitada sin error visible, no verificada independientemente. No equivale a prueba de rendimiento sostenido ni de inferencia distribuida.

## Optimización
COMPROBADO en diagnóstico de procesos aportado: Chrome 4010 MiB, ChatGPT 1757, Claude 1189, Gemini 498, Edge 608, WebView2 1306, working sets agrupados con posible memoria compartida. No representan RAM recuperable garantizada.
COMPROBADO en transcripción Texto pegado(20261202-004215).txt, líneas 303–327: eliminación de dos instaladores confirmada por usuario sin error visible; dos pares de duplicados por SHA-256; medición posterior pegada repetidamente, sin resultado. REPORTADO: limpieza Windows iniciada y usuario continuará remotamente. NO VERIFICADO: memoria y disco posteriores.
No tocar Aspel/Firebird, red, seguridad, CCTV, sincronización ni tareas activas. No incorporar nombres de archivos personales.

PROPUESTA: medir memoria tras optimización y fijar límites de CPU/RAM/concurrencia; evaluar inferencia local solo tras resolución de P1 y autorización separada. Sin adquisición ni instalación en este encargo.
