# Zultek · Tienda de tecnología con SmartPass 360

**Proyecto final integrador de Aplicaciones Web · CBTIS 272 · 5.º semestre (tercer parcial)**

- **Integrantes:** Natanael Morales Gomez · America Azul Chan Chuc
- **Grupo:** *(completar)*
- **Aplicación publicada (Render):** *(pegar la URL pública)*
- **Repositorio:** https://github.com/mannynga/Zultek · rama `tercer-parcial`

## Qué hace
Zultek es una tienda de electrónica con cuentas, administrador, carrito con **reserva temporal** de existencias y pedidos.
**SmartPass 360** convierte cada pedido en un **pase digital con código QR** que el personal valida al entregar:

1. **Reserva real:** al confirmar el pedido, la API guarda en MongoDB el pedido con su pase (`folio_publico`, `token_qr`, `estado = ACTIVO`, fechas).
2. **Pase digital:** pantalla con folio, estado en color, productos, cuenta regresiva y QR. Se puede compartir, descargar y se actualiza sola.
3. **Validación:** el administrador escanea el QR (o escribe el folio). La API **acepta una vez**, rechaza el segundo intento y explica el motivo (utilizado, vencido, cancelado, inexistente).
4. **Aplicación moderna:** funciona en celular, se instala (PWA), tiene página sin conexión y un tablero con estadísticas.

> El QR **no decide nada**: solo lleva un enlace con un token al azar. La API consulta MongoDB y decide.
> El QR no contiene nombre, teléfono, dirección ni claves.

## Estados del pase
`ACTIVO → UTILIZADO` (primer escaneo válido; nunca regresa) · `ACTIVO → VENCIDO` · `ACTIVO → CANCELADO`.
Un pase tiene un solo estado a la vez y conserva `creado_en`, `vence_en`, `utilizado_en` y `validado_por`.

## Rutas nuevas
| Ruta | Función | Acceso |
|---|---|---|
| `/pedido/<id>/pase` | Abre el pase del pedido | Dueño del pedido |
| `/pase/<token>` · `/api/pase/<token>` · `/qr/pase/<token>.png` | Pase, estado en vivo e imagen del QR | Quien tiene el token |
| `/admin/escaner` · `POST /api/validar` | Escáner y validación atómica | Administrador |
| `/admin/tablero` · `/api/estadisticas` | Tablero con datos de MongoDB | Administrador |
| `/manifest.webmanifest` · `/sw.js` · `/sin-conexion` | PWA | Todos |

## Cómo probar (3 minutos)
1. Entra con una cuenta de cliente, agrega un producto, **Confirmar pedido** → aparece el pase con QR.
2. En otro dispositivo entra como **administrador** → **Escáner** → apunta al QR. Verde = aceptado.
3. Escanea otra vez: rojo con la hora del primer acceso.
4. **Tablero:** los números coinciden con la colección `pedidos` de Atlas.
5. En el celular: menú del navegador → **Instalar app / Agregar a pantalla de inicio**. Modo avión → pantalla “Sin conexión”.

Pruebas completas: [`docs/PRUEBAS.md`](docs/PRUEBAS.md) (T01–T12) · Ficha: [`docs/FICHA_PROYECTO.md`](docs/FICHA_PROYECTO.md) · Guion: [`docs/GUION_DEMO.md`](docs/GUION_DEMO.md)

## Ejecutar en local (Windows / PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:MONGO_URI = "mongodb+srv://USUARIO:CONTRASENA@CLUSTER.mongodb.net/"
python app.py
```
Abre http://127.0.0.1:5000. En local el QR apunta a localhost; el QR válido es el de Render (o define `APP_BASE_URL`).

## Variables de entorno (ver `.env.example`; el `.env` NO se sube)
| Variable | Uso |
|---|---|
| `MONGO_URI` | Cadena de MongoDB Atlas (**obligatoria**, nunca en el código) |
| `SECRET_KEY` | Clave privada de sesión (**obligatoria** en Render) |
| `ADMIN_CODIGO` | Código para crear administradores en `/admin/registro` |
| `PASE_MINUTOS` | Opcional. Vigencia del pase en minutos (por defecto 1440 = 24 h). Pon `1` solo para probar VENCIDO |
| `RESERVA_MINUTOS` | Opcional. Duración de la reserva del carrito (por defecto 5) |
| `APP_BASE_URL` | Opcional. Solo si el QR sale con localhost |

## Publicación en Render
Build: `pip install -r requirements.txt` · Start: `gunicorn app:app` · MongoDB Atlas debe permitir la conexión desde Render (Network Access).

## Estructura
```
app.py          CRUD original y API /api/productos
extras.py       cuentas, admin, carrito con reserva temporal, pedidos (crean el pase)
smartpass.py    pase digital, QR, validacion atomica, tablero y PWA
templates/      pase.html, escaner.html, tablero.html, sin_conexion.html y el resto
static/         smartpass.css, pase.js, escaner.js, tablero.js, pwa.js, sw.js, iconos
docs/           PRUEBAS.md, FICHA_PROYECTO.md, GUION_DEMO.md, capturas/
```
Colecciones (`catalogo_electronica`): `productos`, `reservas`, `pedidos` (con `pase`), `usuarios`, `imagenes`.
