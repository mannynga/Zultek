"""SmartPass 360 para Zultek: pase digital con QR, validacion, tablero y PWA.

Este archivo SOLO AGREGA rutas. La tienda (carrito, pedidos, admin) sigue
funcionando igual; el pase se guarda dentro del documento del pedido:

    pedidos.pase = {
        folio_publico, token_qr, estado, creado_en, vence_en,
        utilizado_en, validado_por
    }

Estados del pase (solo uno a la vez):
    ACTIVO --validar--> UTILIZADO      (nunca regresa a ACTIVO)
    ACTIVO --tiempo---> VENCIDO
    ACTIVO --admin cancela el pedido--> CANCELADO

El QR NO decide nada: solo lleva un enlace con un token al azar. Quien decide
si el pase es valido es la API, consultando MongoDB. La validacion es UNA sola
operacion atomica (find_one_and_update con filtro estado == ACTIVO), asi que
si dos personas escanean casi a la vez, solo la primera lo logra.
"""
import io
import json
import os
import re
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps

import segno
from bson import ObjectId
from flask import (abort, flash, g, jsonify, make_response, redirect,
                   render_template, request, send_from_directory, session,
                   url_for)
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

ACTIVO, UTILIZADO, VENCIDO, CANCELADO = (
    "ACTIVO", "UTILIZADO", "VENCIDO", "CANCELADO")
ESTADOS_PASE = (ACTIVO, UTILIZADO, VENCIDO, CANCELADO)
MOTIVOS = {
    ACTIVO: "Pase válido. Preséntalo para que lo validen.",
    UTILIZADO: "Este pase ya fue utilizado.",
    VENCIDO: "Este pase venció y ya no se puede usar.",
    CANCELADO: "El pedido fue cancelado. Este pase no es válido.",
}
TOKEN_VALIDO = re.compile(r"[A-Za-z0-9_-]{16,64}")
FOLIO_VALIDO = re.compile(r"ZK-[A-Z0-9]{8}")
ZONA = timezone(timedelta(hours=-5))      # Cancun: UTC-5 todo el año
LIMITE_ESTADISTICAS = 5000


# ------------------------- Funciones simples -------------------------
def minutos_pase():
    """Vigencia del pase. Por defecto 24 horas; PASE_MINUTOS la cambia
    (por ejemplo 1 para probar el estado VENCIDO sin esperar)."""
    try:
        minutos = int(os.environ.get("PASE_MINUTOS", "1440"))
    except ValueError:
        minutos = 1440
    return max(1, min(minutos, 43200))


def ahora():
    return datetime.now(timezone.utc)


def como_utc(valor):
    """MongoDB devuelve las fechas sin zona; siempre son UTC."""
    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)
    return valor


def iso(valor):
    if not isinstance(valor, datetime):
        return None
    return como_utc(valor).isoformat().replace("+00:00", "Z")


def hora_txt(valor, segundos=False):
    if not isinstance(valor, datetime):
        return ""
    formato = "%d/%m/%Y %H:%M:%S" if segundos else "%d/%m/%Y %H:%M"
    return como_utc(valor).astimezone(ZONA).strftime(formato)


def dinero_txt(centavos):
    try:
        return "${:,.2f}".format(int(centavos) / 100)
    except (TypeError, ValueError):
        return "—"


def nuevo_pase(momento=None):
    """Datos del pase que se guardan dentro del pedido (estado ACTIVO)."""
    momento = momento or ahora()
    return {
        "folio_publico": "ZK-" + secrets.token_hex(4).upper(),
        "token_qr": secrets.token_urlsafe(24),   # al azar: sin datos personales
        "estado": ACTIVO,
        "creado_en": momento,
        "vence_en": momento + timedelta(minutes=minutos_pase()),
        "utilizado_en": None,
        "validado_por": None,
    }


def estado_efectivo(pedido, momento=None):
    """Un solo estado: lo guardado en Atlas, ajustado por el tiempo y por
    la cancelacion del pedido."""
    momento = momento or ahora()
    pase = pedido.get("pase") or {}
    guardado = pase.get("estado")
    if guardado == UTILIZADO:
        return UTILIZADO                       # nunca regresa a ACTIVO
    if guardado == CANCELADO or pedido.get("estado") == "Cancelado":
        return CANCELADO
    vence = pase.get("vence_en")
    if guardado == VENCIDO:
        return VENCIDO
    if guardado == ACTIVO:
        if isinstance(vence, datetime) and como_utc(vence) <= momento:
            return VENCIDO
        return ACTIVO
    return VENCIDO


def extraer_codigo(texto):
    """El escaner puede mandar el enlace completo, el token o el folio."""
    t = (texto or "").strip()
    m = re.search(r"/pase/([A-Za-z0-9_-]{16,64})", t)
    if m:
        return "token", m.group(1)
    if TOKEN_VALIDO.fullmatch(t):
        return "token", t
    folio = t.upper()
    if FOLIO_VALIDO.fullmatch(folio):
        return "folio", folio
    return None, None


def registrar_smartpass(app, base_datos):
    pedidos = base_datos["pedidos"]
    usuarios = base_datos["usuarios"]

    # ------------------------- Preparacion -------------------------
    try:
        pedidos.create_index("pase.token_qr", unique=True, sparse=True,
                             name="pase_token_unico")
        pedidos.create_index("pase.folio_publico", unique=True, sparse=True,
                             name="pase_folio_unico")
        # Pedidos anteriores a SmartPass: se les agrega su pase (es seguro
        # repetirlo: solo toca los que todavia no lo tienen).
        for p in list(pedidos.find({"pase": {"$exists": False}},
                                   {"_id": 1}).limit(1000)):
            pedidos.update_one({"_id": p["_id"], "pase": {"$exists": False}},
                               {"$set": {"pase": nuevo_pase()}})
    except PyMongoError as error:
        app.logger.warning("No se pudo preparar SmartPass en Atlas: %s", error)

    # ------------------------- Utilidades -------------------------
    def es_admin():
        if "sp_admin" not in g:
            g.sp_admin = False
            uid = session.get("uid")
            if uid and ObjectId.is_valid(uid):
                try:
                    cuenta = usuarios.find_one({"_id": ObjectId(uid)})
                    g.sp_admin = bool(cuenta and cuenta.get("rol") == "admin")
                except PyMongoError:
                    pass
        return g.sp_admin

    def solo_admin(api=False):
        def decorador(vista):
            @wraps(vista)
            def envoltura(*args, **kwargs):
                if not session.get("uid"):
                    if api:
                        abort(403, description="Inicia sesión como "
                                               "administrador.")
                    flash("Inicia sesión como administrador.", "warning")
                    return redirect(url_for("iniciar_sesion"))
                if not es_admin():
                    abort(403, description="Solo el administrador puede "
                                           "hacer esto.")
                return vista(*args, **kwargs)
            return envoltura
        return decorador

    def base_publica():
        """En Render usa su URL publica; nunca localhost en la entrega."""
        for variable in ("APP_BASE_URL", "RENDER_EXTERNAL_URL"):
            valor = os.environ.get(variable, "").strip().rstrip("/")
            if valor.startswith(("http://", "https://")):
                return valor
        return request.url_root.rstrip("/")

    def enlace_pase(token):
        return base_publica() + url_for("ver_pase", token=token)

    app.jinja_env.globals.update(enlace_pase=enlace_pase)

    def pedido_por_token(token):
        if not TOKEN_VALIDO.fullmatch(token or ""):
            abort(404, description="El enlace del pase no es válido.")
        pedido = pedidos.find_one({"pase.token_qr": token})
        if pedido is None:
            abort(404, description="PASE NO ENCONTRADO. Revisa el código QR.")
        return pedido

    def asegurar_pase(pedido):
        if not pedido.get("pase"):
            pedidos.update_one(
                {"_id": pedido["_id"], "pase": {"$exists": False}},
                {"$set": {"pase": nuevo_pase()}})
            pedido = pedidos.find_one({"_id": pedido["_id"]}) or pedido
        return pedido

    def segundos_restantes(pedido):
        pase = pedido.get("pase") or {}
        vence = pase.get("vence_en")
        if estado_efectivo(pedido) != ACTIVO or not isinstance(vence, datetime):
            return 0
        return max(0, int((como_utc(vence) - ahora()).total_seconds()))

    def vista_pase(pedido):
        pase = pedido.get("pase") or {}
        estado = estado_efectivo(pedido)
        lineas = []
        for i in pedido.get("items", []):
            try:
                cantidad = int(i.get("cantidad", 0))
                subtotal = dinero_txt(int(i.get("precio_cent", 0)) * cantidad)
            except (TypeError, ValueError):
                cantidad, subtotal = 0, "—"
            lineas.append({"nombre": i.get("nombre", ""),
                           "cantidad": cantidad, "subtotal": subtotal})
        nombre = (pedido.get("usuario") or "").split()
        return {
            "folio": pase.get("folio_publico", ""),
            "estado": estado,
            "motivo": MOTIVOS[estado],
            "numero": str(pedido["_id"])[-6:].upper(),
            "cliente": nombre[0] if nombre else "",
            "creado_txt": hora_txt(pedido.get("creado")),
            "vence_txt": hora_txt(pase.get("vence_en")),
            "utilizado_txt": hora_txt(pase.get("utilizado_en"), True),
            "validado_por": pase.get("validado_por") or "",
            "segundos": segundos_restantes(pedido),
            "items": lineas,
            "total_txt": dinero_txt(pedido.get("total_cent")),
        }

    def sin_cache(respuesta):
        respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    # ------------------------- Pase del cliente -------------------------
    @app.route("/pedido/<id>/pase")
    def pase_de_pedido(id):
        """Lleva al cliente al pase de SU pedido."""
        if not session.get("uid"):
            flash("Inicia sesión para ver tu pase.", "warning")
            return redirect(url_for("iniciar_sesion"))
        if not ObjectId.is_valid(id):
            abort(404, description="Ese pedido no existe.")
        pedido = pedidos.find_one({"_id": ObjectId(id)})
        if pedido is None or (pedido.get("usuario_id") != session["uid"]
                              and not es_admin()):
            abort(404, description="Ese pedido no existe.")
        pedido = asegurar_pase(pedido)
        return redirect(url_for("ver_pase", token=pedido["pase"]["token_qr"]))

    @app.route("/pase/<token>")
    def ver_pase(token):
        # Pagina publica: sin telefono ni direccion. El estado se consulta
        # en MongoDB cada vez que se abre.
        pedido = pedido_por_token(token)
        return sin_cache(make_response(render_template(
            "pase.html", token=token, v=vista_pase(pedido))))

    @app.route("/api/pase/<token>")
    def api_pase(token):
        pedido = pedido_por_token(token)
        v = vista_pase(pedido)
        pase = pedido.get("pase") or {}
        return sin_cache(jsonify({
            "folio": v["folio"], "estado": v["estado"], "motivo": v["motivo"],
            "segundos_restantes": v["segundos"],
            "utilizado_en": iso(pase.get("utilizado_en")),
            "utilizado_txt": v["utilizado_txt"]}))

    @app.route("/qr/pase/<token>.png")
    def qr_pase(token):
        pedido_por_token(token)
        salida = io.BytesIO()
        segno.make(enlace_pase(token), error="m", micro=False).save(
            salida, kind="png", scale=8, border=3)
        respuesta = make_response(salida.getvalue())
        respuesta.headers["Content-Type"] = "image/png"
        if request.args.get("descargar"):
            respuesta.headers["Content-Disposition"] = (
                'attachment; filename="pase-' + token[:8] + '.png"')
        return sin_cache(respuesta)

    # ------------------------- Validacion -------------------------
    def validar(texto, operador):
        """-> (resultado, pedido). resultado: ACEPTADO, NO_ENCONTRADO,
        UTILIZADO, VENCIDO, CANCELADO o REVISAR."""
        tipo, valor = extraer_codigo(texto)
        if tipo is None:
            return "NO_ENCONTRADO", None
        clave = "pase.token_qr" if tipo == "token" else "pase.folio_publico"
        pedido = pedidos.find_one({clave: valor})
        if pedido is None:
            return "NO_ENCONTRADO", None
        momento = ahora()
        # UN solo paso atomico: solo acepta un pase que todavia sea ACTIVO,
        # no haya vencido y cuyo pedido no este cancelado.
        aceptado = pedidos.find_one_and_update(
            {"_id": pedido["_id"], "pase.estado": ACTIVO,
             "pase.vence_en": {"$gt": momento},
             "estado": {"$ne": "Cancelado"}},
            {"$set": {"pase.estado": UTILIZADO, "pase.utilizado_en": momento,
                      "pase.validado_por": operador}},
            return_document=ReturnDocument.AFTER)
        if aceptado is not None:
            return "ACEPTADO", aceptado
        # No se pudo: se explica el motivo exacto sin modificar el pase.
        actual = pedidos.find_one({"_id": pedido["_id"]}) or pedido
        estado = estado_efectivo(actual)
        if (estado == VENCIDO
                and (actual.get("pase") or {}).get("estado") == ACTIVO):
            pedidos.update_one(
                {"_id": actual["_id"], "pase.estado": ACTIVO},
                {"$set": {"pase.estado": VENCIDO, "pase.vencido_en": momento}})
        if estado == ACTIVO:   # cambio justo en este instante: reintentar
            return "REVISAR", actual
        return estado, actual

    @app.route("/api/validar", methods=["POST"])
    @solo_admin(api=True)
    def api_validar():
        datos = request.get_json(silent=True)
        codigo = datos.get("codigo") if isinstance(datos, dict) else None
        if not isinstance(codigo, str) or not codigo.strip() \
                or len(codigo) > 300:
            abort(400, description="Envía el código o folio del pase.")
        resultado, pedido = validar(codigo, session.get("nombre") or "admin")
        if resultado == "NO_ENCONTRADO":
            return sin_cache(jsonify({
                "resultado": "RECHAZADO", "estado": "NO_ENCONTRADO",
                "mensaje": "PASE NO ENCONTRADO"})), 404
        pase = pedido.get("pase") or {}
        folio = pase.get("folio_publico", "")
        if resultado == "ACEPTADO":
            return sin_cache(jsonify({
                "resultado": "ACEPTADO", "estado": UTILIZADO,
                "mensaje": "PASE ACEPTADO", "folio": folio,
                "productos": [{"nombre": i.get("nombre", ""),
                               "cantidad": i.get("cantidad", 0)}
                              for i in pedido.get("items", [])],
                "validado_en": iso(pase.get("utilizado_en")),
                "validado_txt": hora_txt(pase.get("utilizado_en"), True)}))
        if resultado == "REVISAR":
            return sin_cache(jsonify({
                "resultado": "REVISAR", "estado": "REVISAR", "folio": folio,
                "mensaje": "El pase cambió mientras se validaba. "
                           "Intenta de nuevo."})), 409
        return sin_cache(jsonify({
            "resultado": "RECHAZADO", "estado": resultado, "folio": folio,
            "mensaje": MOTIVOS[resultado],
            "utilizado_en": iso(pase.get("utilizado_en")),
            "validado_txt": hora_txt(pase.get("utilizado_en"), True)})), 409

    @app.route("/admin/escaner")
    @solo_admin()
    def admin_escaner():
        return render_template("escaner.html")

    # ------------------------- Tablero -------------------------
    @app.route("/admin/tablero")
    @solo_admin()
    def admin_tablero():
        return render_template("tablero.html")

    @app.route("/api/estadisticas")
    @solo_admin(api=True)
    def api_estadisticas():
        """Todo sale de MongoDB; el navegador no inventa ningun numero."""
        momento = ahora()
        conteo = {e: 0 for e in ESTADOS_PASE}
        productos = {}
        docs = list(pedidos.find(
            {"pase": {"$exists": True}},
            {"pase": 1, "estado": 1, "items": 1}).limit(LIMITE_ESTADISTICAS))
        for d in docs:
            conteo[estado_efectivo(d, momento)] += 1
            for i in d.get("items", []):
                try:
                    nombre = i.get("nombre", "")
                    productos[nombre] = (productos.get(nombre, 0)
                                         + int(i.get("cantidad", 0)))
                except (TypeError, ValueError):
                    pass
        mas = None
        if productos:
            nombre = max(productos, key=lambda n: (productos[n], n))
            mas = {"nombre": nombre, "unidades": productos[nombre]}
        ultimas = []
        recientes = pedidos.find(
            {"pase.utilizado_en": {"$ne": None}},
            {"pase": 1, "estado": 1}).sort("pase.utilizado_en", -1).limit(10)
        for d in recientes:
            pase = d.get("pase") or {}
            ultimas.append({"folio": pase.get("folio_publico", ""),
                            "estado": estado_efectivo(d, momento),
                            "hora": hora_txt(pase.get("utilizado_en"), True),
                            "por": pase.get("validado_por") or ""})
        return sin_cache(jsonify({
            "total": len(docs),
            "activas": conteo[ACTIVO], "utilizadas": conteo[UTILIZADO],
            "vencidas": conteo[VENCIDO], "canceladas": conteo[CANCELADO],
            "mas_solicitado": mas, "ultimas": ultimas,
            "actualizado_en": hora_txt(momento, True)}))

    # ------------------------- PWA -------------------------
    @app.route("/manifest.webmanifest")
    def manifest():
        def icono(nombre, lado, uso):
            return {"src": url_for("static", filename="img/" + nombre),
                    "sizes": "%dx%d" % (lado, lado), "type": "image/png",
                    "purpose": uso}
        datos = {
            "name": "Zultek · Tienda de tecnología",
            "short_name": "Zultek",
            "description": "Compra y presenta tu pase digital con código QR.",
            "lang": "es", "dir": "ltr",
            "start_url": "/", "scope": "/", "display": "standalone",
            "orientation": "portrait",
            "background_color": "#07070b", "theme_color": "#07070b",
            "icons": [icono("icon-192.png", 192, "any"),
                      icono("icon-512.png", 512, "any"),
                      icono("icon-maskable-512.png", 512, "maskable")],
        }
        respuesta = make_response(json.dumps(datos, ensure_ascii=False))
        respuesta.headers["Content-Type"] = (
            "application/manifest+json; charset=utf-8")
        respuesta.headers["Cache-Control"] = "no-cache"
        return respuesta

    @app.route("/sw.js")
    def service_worker():
        # Se sirve desde la raiz para que controle TODO el sitio.
        respuesta = send_from_directory(
            app.static_folder, "sw.js", mimetype="application/javascript")
        respuesta.headers["Cache-Control"] = "no-cache"
        respuesta.headers["Service-Worker-Allowed"] = "/"
        return respuesta

    @app.route("/sin-conexion")
    def sin_conexion():
        return render_template("sin_conexion.html")
