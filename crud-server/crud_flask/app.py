from flask import Flask, render_template, request, redirect, url_for, make_response, session
from flask_wtf.csrf import CSRFProtect
from werkzeug.serving import WSGIRequestHandler, run_simple
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import html
import time

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "clave-secreta-para-practica")

# Cookies seguras
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False

# CSRF activo
app.config["WTF_CSRF_ENABLED"] = True
app.config["WTF_CSRF_TIME_LIMIT"] = None
csrf = CSRFProtect(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "productos.db")


# Usuario de laboratorio seguro.
# Usuario: admin
# Contraseña: admin123
ADMIN_USER = "admin"
ADMIN_PASSWORD_HASH = generate_password_hash("admin123")

# Control simple contra fuerza bruta
FAILED_ATTEMPTS = {}
MAX_ATTEMPTS = 3
BLOCK_TIME = 60


class SecureRequestHandler(WSGIRequestHandler):
    server_version = "CRUDServer"
    sys_version = ""


def crear_base_datos():
    conexion = sqlite3.connect(DB_NAME)
    cursor = conexion.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            precio REAL NOT NULL,
            cantidad INTEGER NOT NULL
        )
    """)

    conexion.commit()
    conexion.close()


def obtener_conexion():
    conexion = sqlite3.connect(DB_NAME)
    conexion.row_factory = sqlite3.Row
    return conexion


def validar_producto(nombre, precio_raw, cantidad_raw):
    nombre = nombre.strip()

    if not nombre:
        return None, "Error: el nombre del producto no puede estar vacío."

    if len(nombre) > 100:
        return None, "Error: el nombre del producto no puede superar los 100 caracteres."

    try:
        precio = float(precio_raw)
        cantidad = int(cantidad_raw)
    except ValueError:
        return None, "Error: el precio y la cantidad deben ser valores numéricos válidos."

    if precio < 0:
        return None, "Error: el precio no puede ser negativo."

    if cantidad < 0:
        return None, "Error: la cantidad no puede ser negativa."

    if precio > 999999999:
        return None, "Error: el precio ingresado es demasiado alto."

    if cantidad > 1000000:
        return None, "Error: la cantidad ingresada es demasiado alta."

    # Protección contra Stored XSS:
    # se escapa antes de almacenar para evitar guardar HTML/JS ejecutable.
    nombre_seguro = html.escape(nombre)

    return {
        "nombre": nombre_seguro,
        "precio": precio,
        "cantidad": cantidad
    }, None


def login_requerido():
    return session.get("usuario") == ADMIN_USER


@app.after_request
def agregar_cabeceras_seguridad(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'; "
        "object-src 'none'; "
        "img-src 'self' data:; "
        "style-src 'self'; "
        "script-src 'self'; "
        "connect-src 'self'; "
        "font-src 'self'; "
        "media-src 'self'; "
        "manifest-src 'self'"
    )

    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=(), payment=()"
    response.headers["X-Permitted-Cross-Domain-Policies"] = "none"
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"

    return response


@app.errorhandler(404)
def pagina_no_encontrada(error):
    return make_response("Error: recurso no encontrado.", 404)


@app.errorhandler(405)
def metodo_no_permitido(error):
    return make_response("Error: método no permitido.", 405)


@app.errorhandler(400)
def solicitud_incorrecta(error):
    return make_response("Error: solicitud incorrecta.", 400)


@app.errorhandler(500)
def error_interno(error):
    return make_response("Error interno del servidor.", 500)


@app.route("/login", methods=["GET", "POST"])
def login():
    ip_cliente = request.remote_addr or "desconocido"
    ahora = time.time()

    registro = FAILED_ATTEMPTS.get(ip_cliente, {"intentos": 0, "bloqueado_hasta": 0})

    if registro["bloqueado_hasta"] > ahora:
        segundos = int(registro["bloqueado_hasta"] - ahora)
        return render_template(
            "login.html",
            error=f"Demasiados intentos fallidos. Intente nuevamente en {segundos} segundos."
        ), 429

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "")

        if usuario == ADMIN_USER and check_password_hash(ADMIN_PASSWORD_HASH, password):
            session["usuario"] = usuario
            FAILED_ATTEMPTS.pop(ip_cliente, None)
            return redirect(url_for("index"))

        registro["intentos"] += 1

        if registro["intentos"] >= MAX_ATTEMPTS:
            registro["bloqueado_hasta"] = ahora + BLOCK_TIME
            registro["intentos"] = 0

        FAILED_ATTEMPTS[ip_cliente] = registro

        return render_template("login.html", error="Credenciales incorrectas."), 401

    return render_template("login.html", error=None)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def index():
    if not login_requerido():
        return redirect(url_for("login"))

    conexion = obtener_conexion()
    productos = conexion.execute("SELECT * FROM productos ORDER BY id DESC").fetchall()
    conexion.close()

    return render_template("index.html", productos=productos)


@app.route("/crear", methods=["GET", "POST"])
def crear():
    if not login_requerido():
        return redirect(url_for("login"))

    if request.method == "POST":
        datos, error = validar_producto(
            request.form.get("nombre", ""),
            request.form.get("precio", ""),
            request.form.get("cantidad", "")
        )

        if error:
            return make_response(error, 400)

        conexion = obtener_conexion()
        conexion.execute(
            "INSERT INTO productos (nombre, precio, cantidad) VALUES (?, ?, ?)",
            (datos["nombre"], datos["precio"], datos["cantidad"])
        )
        conexion.commit()
        conexion.close()

        return redirect(url_for("index"))

    return render_template("crear.html")


@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    if not login_requerido():
        return redirect(url_for("login"))

    conexion = obtener_conexion()

    producto = conexion.execute(
        "SELECT * FROM productos WHERE id = ?",
        (id,)
    ).fetchone()

    if producto is None:
        conexion.close()
        return make_response("Error: producto no encontrado.", 404)

    if request.method == "POST":
        datos, error = validar_producto(
            request.form.get("nombre", ""),
            request.form.get("precio", ""),
            request.form.get("cantidad", "")
        )

        if error:
            conexion.close()
            return make_response(error, 400)

        conexion.execute(
            "UPDATE productos SET nombre = ?, precio = ?, cantidad = ? WHERE id = ?",
            (datos["nombre"], datos["precio"], datos["cantidad"], id)
        )
        conexion.commit()
        conexion.close()

        return redirect(url_for("index"))

    conexion.close()
    return render_template("editar.html", producto=producto)


@app.route("/eliminar/<int:id>", methods=["POST"])
def eliminar(id):
    if not login_requerido():
        return redirect(url_for("login"))

    conexion = obtener_conexion()

    producto = conexion.execute(
        "SELECT * FROM productos WHERE id = ?",
        (id,)
    ).fetchone()

    if producto is None:
        conexion.close()
        return make_response("Error: producto no encontrado.", 404)

    conexion.execute("DELETE FROM productos WHERE id = ?", (id,))
    conexion.commit()
    conexion.close()

    return redirect(url_for("index"))


# Ruta segura para demostrar la corrección de SQL Injection.
# Se mantiene como búsqueda parametrizada.
@app.route("/sqli")
def sqli():
    if not login_requerido():
        return redirect(url_for("login"))

    q = request.args.get("q", "")

    conexion = obtener_conexion()

    productos = conexion.execute(
        "SELECT id, nombre, precio, cantidad FROM productos WHERE nombre = ?",
        (q,)
    ).fetchall()

    conexion.close()

    salida = "Búsqueda segura ejecutada.\n\n"
    salida += "Resultados:\n"

    for producto in productos:
        salida += f"{producto['id']} | {producto['nombre']} | {producto['precio']} | {producto['cantidad']}\n"

    if not productos:
        salida += "Sin resultados\n"

    response = make_response(salida, 200)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response


@app.route("/robots.txt")
def robots():
    contenido = "User-agent: *\nDisallow:\n"
    response = make_response(contenido, 200)
    response.headers["Content-Type"] = "text/plain; charset=utf-8"
    return response


@app.route("/sitemap.xml")
def sitemap():
    contenido = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url>
        <loc>http://localhost:5000/</loc>
    </url>
    <url>
        <loc>http://localhost:5000/crear</loc>
    </url>
</urlset>
"""
    response = make_response(contenido, 200)
    response.headers["Content-Type"] = "application/xml; charset=utf-8"
    return response


if __name__ == "__main__":
    crear_base_datos()

    run_simple(
        hostname="0.0.0.0",
        port=5000,
        application=app,
        use_debugger=False,
        use_reloader=False,
        request_handler=SecureRequestHandler
    )
