# Relevo P1-B — GPT, 4 diciembre 2026
Base A: ac9f7bbbf16cc30424256b1dd89329b9b151aa3d. Alan revocó el turno interrumpido de Codex y encargó la continuación a GPT. Cinco cambios recibidos por texto; los dos fragmentos de adaptadores se reconstruyeron sobre A, los tres archivos nuevos se transcribieron con terminadores SQL explícitos. No se acredita identidad byte a byte con el árbol local de Codex. Rama original intacta.

Se añade prueba HMAC de presencia, revocación del acceso directo al reloj, recibo idempotente, claves independientes y migración 0006. Se adaptó fixture de prueba y caso de ausencia, se añadieron pruebas de firma, concurrencia, replay, rotación, límites temporales, ACL y separación de secretos. La configuración de presencia es opt-in; sin clave no se acredita presencia por mensajes. No se provisionan secretos reales ni se ejecuta contra Telegram real. 

Pendiente: CI exacto del nuevo commit, auditoría independiente, restauración aislada, prueba de gateway/retención de recibos y decisión de etapa C después de evaluación B. No merge, despliegue ni cambios a servicios. P2 conserva cierre condicional LAB, producción NO-GO.
