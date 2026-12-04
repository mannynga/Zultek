# Pruebas SmartPass 360 (T01 a T12) · Zultek

**Dónde probar:** en la URL de Render (no en localhost). Ventana normal = cliente, otra ventana o celular = administrador.
**Antes:** crea 1 cuenta de cliente y 1 de administrador. En `/admin` deja un producto con existencias (≥ 5).
**Para T07:** en Render > Environment pon `PASE_MINUTOS=1`, crea el pedido, espera 1 minuto y escanea. **Al terminar, bórrala** (vuelve a 24 h).
**Capturas:** guarda en `docs/capturas/` con el nombre indicado. **Nunca** captures `MONGO_URI` ni la pestaña Environment con valores visibles.

| ID | Prueba | Cómo hacerla | Resultado esperado | Captura | ¿Pasó? |
|---|---|---|---|---|---|
| T01 | Reserva correcta | Cliente agrega al carrito y confirma el pedido | Se abre el pase con folio `ZK-…`, estado ACTIVO y QR. En Atlas (`pedidos`) el documento tiene `pase.folio_publico`, `pase.token_qr`, `pase.estado = ACTIVO`, `creado_en`, `vence_en` | `T01-pase.png` + `T01-atlas.png` | |
| T02 | Datos incompletos | En confirmar pedido deja vacío el nombre o la dirección | Mensaje claro, no se crea el pedido | `T02-error.png` | |
| T03 | Cupo o producto agotado | Producto con existencias 1: el cliente A lo aparta; el B intenta agregarlo | B ve “Sin disponibilidad”; no se crea reserva inválida | `T03-agotado.png` | |
| T04 | Primer escaneo | Admin abre **Escáner** y escanea el QR del pase (desde otro celular o pantalla) | Pantalla VERDE “ACEPTADO” con folio y hora. En Atlas: `pase.estado = UTILIZADO`, `utilizado_en` con fecha | `T04-verde.png` + `T04-atlas.png` | |
| T05 | Segundo escaneo | Escanea el MISMO QR otra vez | Pantalla ROJA “UTILIZADO” y la hora del primer acceso. En Atlas `utilizado_en` no cambió | `T05-rojo.png` | |
| T06 | Token inexistente | En el escáner escribe `ZK-00000000` (o escanea un QR cualquiera) | ROJO “PASE NO ENCONTRADO” | `T06-no-encontrado.png` | |
| T07 | Pase vencido | Con `PASE_MINUTOS=1`: crea pedido, espera 1 min, escanea | ROJO “VENCIDO”. En Atlas `pase.estado = VENCIDO` y `utilizado_en` vacío | `T07-vencido.png` | |
| T08 | Pase cancelado | El cliente cancela un pedido Pendiente (o el admin lo cancela) y se escanea su QR | ROJO “CANCELADO”. En Atlas `pase.estado = CANCELADO` | `T08-cancelado.png` | |
| T09 | Cámara denegada | En el escáner niega el permiso de cámara | Aviso amarillo y el campo “Escribe el folio” sigue funcionando | `T09-camara.png` | |
| T10 | Sin internet | Instala la app, activa modo avión y ábrela | Pantalla “Sin conexión” con botón “Volver a intentar” (no pantalla en blanco). Al reconectar todo funciona | `T10-sin-conexion.png` | |
| T11 | Vista móvil | Abre pase, escáner y tablero en un celular pequeño | Sin texto cortado ni scroll horizontal | `T11-movil-pase.png`, `T11-movil-tablero.png` | |
| T12 | Versión publicada | Repite crear → escanear → tablero en la URL de Render | Funciona con MongoDB y conserva los datos | `T12-render.png` | |

## Comprobación del tablero (5 registros)
Cuenta a mano en Atlas (colección `pedidos`, campo `pase.estado`) y compara con el tablero.

| Folio | `pase.estado` en Atlas | ¿Coincide con el tablero? |
|---|---|---|
| | | |
| | | |
| | | |
| | | |
| | | |

## Registro de fallas
| Prueba | Qué falló | Causa | Corrección |
|---|---|---|---|
| | | | |
