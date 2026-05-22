from flask import Flask, render_template, request, redirect, url_for, make_response
from flask_wtf.csrf import CSRFProtect
from werkzeug.serving import WSGIRequestHandler, run_simple
import sqlite3
import os
import html

app = Flask(__name__)

# Clave secreta tomada desde variable de entorno.
# Para práctica se deja una clave por defecto, pero en producción siempre debe ir en variable de entorno.
app.secret_key = os.environ.get("SECRET_KEY", "clave-secreta-para-practica")

# Configuración segura de cookies de sesión.
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# En local usamos HTTP, por eso queda False.
# En producción con HTTPS debe ser True.
app.config["SESSION_COOKIE_SECURE"] = False

# Configuración CSRF.
app.config["WTF_CSRF_ENABLED"] = True
app.config["WTF_CSRF_TIME_LIMIT"] = None

csrf = CSRFProtect(app)

# Ruta absoluta de la base de datos.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "productos.db")


class SecureRequestHandler(WSGIRequestHandler):
    """
    Reduce la exposición de versiones en el encabezado Server.
    Evita mostrar Werkzeug/x.x.x Python/x.x.x.
    """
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

    # Escapado preventivo adicional antes de guardar.
    nombre_seguro = html.escape(nombre)

    return {
        "nombre": nombre_seguro,
        "precio": precio,
        "cantidad": cantidad
    }, None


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


@app.route("/")
def index():
    conexion = obtener_conexion()
    productos = conexion.execute("SELECT * FROM productos ORDER BY id DESC").fetchall()
    conexion.close()

    return render_template("index.html", productos=productos)


@app.route("/crear", methods=["GET", "POST"])
def crear():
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
