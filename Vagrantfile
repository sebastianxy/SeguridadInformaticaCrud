Vagrant.configure("2") do |config|
  config.vm.box = "bento/ubuntu-22.04"

  config.vm.hostname = "crud-server"

  # Puerto Flask
  # Host: http://localhost:5000
  # VM:   http://localhost:5000
  config.vm.network "forwarded_port", guest: 5000, host: 5000

  # IP privada opcional para acceder desde el navegador
  config.vm.network "private_network", ip: "192.168.56.10"

  # Carpeta compartida
  config.vm.synced_folder ".", "/vagrant"

  # Recursos de la VM
  config.vm.provider "virtualbox" do |vb|
    vb.name = "CRUD Flask Vagrant"
    vb.memory = "1024"
    vb.cpus = 1
  end

  # Provisionamiento automático
  config.vm.provision "shell", inline: <<-SHELL
    echo "Actualizando paquetes..."
    sudo apt-get update -y

    echo "Instalando dependencias..."
    sudo apt-get install -y python3 python3-pip python3-venv sqlite3

    echo "Creando carpeta del proyecto..."
    mkdir -p /home/vagrant/crud_flask
    mkdir -p /home/vagrant/crud_flask/templates

    echo "Creando entorno virtual..."
    cd /home/vagrant/crud_flask
    python3 -m venv venv

    echo "Instalando Flask..."
    /home/vagrant/crud_flask/venv/bin/pip install flask

    echo "Creando app.py..."
    cat > /home/vagrant/crud_flask/app.py <<'EOF'
from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

DB_NAME = "productos.db"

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

@app.route("/")
def index():
    conexion = obtener_conexion()
    productos = conexion.execute("SELECT * FROM productos").fetchall()
    conexion.close()
    return render_template("index.html", productos=productos)

@app.route("/crear", methods=["GET", "POST"])
def crear():
    if request.method == "POST":
        nombre = request.form["nombre"]
        precio = request.form["precio"]
        cantidad = request.form["cantidad"]

        conexion = obtener_conexion()
        conexion.execute(
            "INSERT INTO productos (nombre, precio, cantidad) VALUES (?, ?, ?)",
            (nombre, precio, cantidad)
        )
        conexion.commit()
        conexion.close()

        return redirect(url_for("index"))

    return render_template("crear.html")

@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    conexion = obtener_conexion()
    producto = conexion.execute("SELECT * FROM productos WHERE id = ?", (id,)).fetchone()

    if request.method == "POST":
        nombre = request.form["nombre"]
        precio = request.form["precio"]
        cantidad = request.form["cantidad"]

        conexion.execute(
            "UPDATE productos SET nombre = ?, precio = ?, cantidad = ? WHERE id = ?",
            (nombre, precio, cantidad, id)
        )
        conexion.commit()
        conexion.close()

        return redirect(url_for("index"))

    conexion.close()
    return render_template("editar.html", producto=producto)

@app.route("/eliminar/<int:id>")
def eliminar(id):
    conexion = obtener_conexion()
    conexion.execute("DELETE FROM productos WHERE id = ?", (id,))
    conexion.commit()
    conexion.close()

    return redirect(url_for("index"))

if __name__ == "__main__":
    crear_base_datos()
    app.run(host="0.0.0.0", port=5000, debug=True)
EOF

    echo "Creando index.html..."
    cat > /home/vagrant/crud_flask/templates/index.html <<'EOF'
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>CRUD de Productos</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 40px;
            background: #f4f6f8;
        }

        h1 {
            color: #222;
        }

        a {
            text-decoration: none;
            color: white;
            background: #2563eb;
            padding: 8px 12px;
            border-radius: 5px;
        }

        .delete {
            background: #dc2626;
        }

        .edit {
            background: #16a34a;
        }

        table {
            width: 100%;
            background: white;
            border-collapse: collapse;
            margin-top: 20px;
        }

        th, td {
            border: 1px solid #ddd;
            padding: 10px;
        }

        th {
            background: #1f2937;
            color: white;
        }
    </style>
</head>
<body>
    <h1>CRUD de Productos</h1>

    <a href="/crear">Agregar producto</a>

    <table>
        <tr>
            <th>ID</th>
            <th>Nombre</th>
            <th>Precio</th>
            <th>Cantidad</th>
            <th>Acciones</th>
        </tr>

        {% for producto in productos %}
        <tr>
            <td>{{ producto["id"] }}</td>
            <td>{{ producto["nombre"] }}</td>
            <td>{{ producto["precio"] }}</td>
            <td>{{ producto["cantidad"] }}</td>
            <td>
                <a class="edit" href="/editar/{{ producto['id'] }}">Editar</a>
                <a class="delete" href="/eliminar/{{ producto['id'] }}" onclick="return confirm('¿Seguro que deseas eliminar este producto?')">Eliminar</a>
            </td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
EOF

    echo "Creando crear.html..."
    cat > /home/vagrant/crud_flask/templates/crear.html <<'EOF'
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Crear Producto</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 40px;
            background: #f4f6f8;
        }

        form {
            background: white;
            padding: 20px;
            width: 350px;
            border-radius: 8px;
        }

        input {
            width: 100%;
            padding: 8px;
            margin-top: 5px;
        }

        button {
            background: #2563eb;
            color: white;
            border: none;
            padding: 10px;
            margin-top: 10px;
            cursor: pointer;
            border-radius: 5px;
        }

        a {
            display: inline-block;
            margin-top: 15px;
            color: #2563eb;
        }
    </style>
</head>
<body>
    <h1>Agregar Producto</h1>

    <form method="POST">
        <label>Nombre:</label><br>
        <input type="text" name="nombre" required><br><br>

        <label>Precio:</label><br>
        <input type="number" step="0.01" name="precio" required><br><br>

        <label>Cantidad:</label><br>
        <input type="number" name="cantidad" required><br><br>

        <button type="submit">Guardar</button>
    </form>

    <a href="/">Volver</a>
</body>
</html>
EOF

    echo "Creando editar.html..."
    cat > /home/vagrant/crud_flask/templates/editar.html <<'EOF'
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Editar Producto</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 40px;
            background: #f4f6f8;
        }

        form {
            background: white;
            padding: 20px;
            width: 350px;
            border-radius: 8px;
        }

        input {
            width: 100%;
            padding: 8px;
            margin-top: 5px;
        }

        button {
            background: #16a34a;
            color: white;
            border: none;
            padding: 10px;
            margin-top: 10px;
            cursor: pointer;
            border-radius: 5px;
        }

        a {
            display: inline-block;
            margin-top: 15px;
            color: #2563eb;
        }
    </style>
</head>
<body>
    <h1>Editar Producto</h1>

    <form method="POST">
        <label>Nombre:</label><br>
        <input type="text" name="nombre" value="{{ producto['nombre'] }}" required><br><br>

        <label>Precio:</label><br>
        <input type="number" step="0.01" name="precio" value="{{ producto['precio'] }}" required><br><br>

        <label>Cantidad:</label><br>
        <input type="number" name="cantidad" value="{{ producto['cantidad'] }}" required><br><br>

        <button type="submit">Actualizar</button>
    </form>

    <a href="/">Volver</a>
</body>
</html>
EOF

    echo "Creando script para ejecutar el servidor..."
    cat > /home/vagrant/crud_flask/run.sh <<'EOF'
#!/bin/bash
cd /home/vagrant/crud_flask
source venv/bin/activate
python app.py
EOF

    chmod +x /home/vagrant/crud_flask/run.sh

    echo "Provisionamiento terminado."
    echo "Para ejecutar el CRUD:"
    echo "cd /home/vagrant/crud_flask"
    echo "./run.sh"
  SHELL
end