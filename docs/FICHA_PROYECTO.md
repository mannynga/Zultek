# Ficha del proyecto · SmartPass 360

- **Nombre:** Zultek · Tienda de tecnología con SmartPass 360
- **Servicio que ofrece:** tienda en línea (catálogo, carrito con reserva temporal, pedidos). SmartPass agrega un **pase digital con QR** a cada pedido, validación en el punto de entrega y tablero de resultados.
- **Integrantes:** Natanael Morales Gomez · America Azul Chan Chuc
- **Aplicación (Render):** *(pegar URL)* · **Repositorio:** https://github.com/mannynga/Zultek (rama `tercer-parcial`)

## Rutas principales
| Método | Ruta | Para qué sirve | Quién |
|---|---|---|---|
| POST | `/pedido/confirmar` | Crea el pedido **y su pase** (folio, token, ACTIVO, vence_en) | Cliente |
| GET | `/pedido/<id>/pase` | Lleva al cliente al pase de su pedido | Cliente |
| GET | `/pase/<token>` | Pase digital (folio, estado, productos, QR). Consulta MongoDB cada vez | Público con el token |
| GET | `/api/pase/<token>` | Estado actual (la pantalla lo consulta cada 5 s) | Público con el token |
| GET | `/qr/pase/<token>.png` | Imagen del QR (solo lleva el enlace) | Público con el token |
| POST | `/api/validar` | Valida un pase (acepta una vez y rechaza después) | Administrador |
| GET | `/admin/escaner` | Pantalla del escáner (cámara + folio manual) | Administrador |
| GET | `/admin/tablero` · `/api/estadisticas` | Tablero y datos agregados desde MongoDB | Administrador |
| GET | `/manifest.webmanifest` · `/sw.js` · `/sin-conexion` | PWA: manifest, service worker y página sin conexión | Todos |

## Estados del pase
`ACTIVO → UTILIZADO` (primer escaneo válido, nunca regresa) · `ACTIVO → VENCIDO` (pasó `vence_en`) · `ACTIVO → CANCELADO` (se cancela el pedido). Solo uno a la vez; se conservan `creado_en`, `vence_en`, `utilizado_en`, `validado_por`.

## Cómo se adaptó la API
- Se **conservó** todo lo original (CRUD, API de productos, carrito, pedidos). El pase vive dentro del documento `pedidos` (`pase`), así no se creó otra base.
- `crear_pedido` ahora guarda `pase` con folio y token al azar (`secrets`), únicos por índice en MongoDB.
- La **validación es una sola operación atómica** (`find_one_and_update` con filtro `pase.estado = ACTIVO`, vigente y pedido no cancelado): si dos personas escanean a la vez, solo la primera gana.
- El QR **no decide**: solo lleva `https://…/pase/<token>`; la API consulta MongoDB. No contiene nombre, teléfono, dirección ni la cadena de conexión.

## Innovación elegida: Compartir pase (+ estado en vivo)
- **Problema que resuelve:** el cliente puede enviar su pase a quien va a recoger el pedido sin tomar capturas, y ve cambiar el estado en cuanto lo escanean.
- **Quién la usa:** el cliente. **Dato que necesita:** el enlace del pase y su estado en MongoDB (`/api/pase/<token>`).
- **Cómo se prueba:** caso normal: botón “Compartir pase” abre el menú del celular; caso de error: en un equipo sin menú nativo se copia el enlace.
- **Evidencia:** video del botón compartir y del pase cambiando a UTILIZADO al escanearlo.
