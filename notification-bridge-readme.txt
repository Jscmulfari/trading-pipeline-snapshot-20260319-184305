Puente real disponible en este runtime:
1. Los eventos del pipeline se escriben en events/events.jsonl
2. notification-bridge.py transforma esos eventos en notifications/outbox.jsonl
3. notification-tail.sh permite leer rápidamente la cola desde este runtime
Limitación real: el push automático al chat de Discord requiere una herramienta nativa de mensajería no expuesta en este runtime.
