# Guion del Demo Day (5 minutos)

| Tiempo | Qué muestras | Quién |
|---|---|---|
| 0:00–0:30 | Problema: tienda en línea donde el pedido necesita comprobarse al entregarlo y no puede usarse dos veces. Público: clientes y personal de entrega | |
| 0:30–1:30 | Crear un pedido real (carrito → confirmar). Abrir Atlas y mostrar el documento con `pase` (folio, token, ACTIVO, fechas) | |
| 1:30–2:15 | Pase digital en el celular; instalar la app (ícono en pantalla de inicio) y abrirla desde ahí. Botón Compartir | |
| 2:15–3:30 | Escáner: primer escaneo VERDE → Atlas muestra UTILIZADO. Segundo escaneo ROJO con la hora original | |
| 3:30–4:15 | Tablero (números = Atlas) y la innovación | |
| 4:15–5:00 | Cómo se adaptó la API: `crear_pedido`, `/api/validar` atómico, QR solo con token. Responder una pregunta | |

**Antes de empezar:** pedido de prueba ya creado como respaldo, sesión de admin abierta en el celular que escanea, app instalada, video de respaldo en el equipo.
**Pregunta típica:** “¿Qué pasa si dos escanean a la vez?” → una sola operación atómica de MongoDB con filtro `estado = ACTIVO`; solo una modifica el documento.
