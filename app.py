import os
import sqlite3
from datetime import date, datetime
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "restaurante.db")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "clave-local-restaurante")
app.config["DATABASE"] = DATABASE


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS platos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            precio REAL NOT NULL,
            categoria TEXT NOT NULL,
            disponible INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS reservas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            telefono TEXT NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            personas INTEGER NOT NULL,
            creada_en TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        );
        """
    )

    if db.execute("SELECT COUNT(*) FROM platos").fetchone()[0] == 0:
        platos = [
            ("Sopa de maní", "Sopa tradicional con carne, papas fritas y perejil.", 25.00, "Entrada"),
            ("Silpancho", "Carne apanada, arroz, papa, huevo y ensalada fresca.", 35.00, "Plato principal"),
            ("Pique macho", "Carne, salchicha, papas fritas y verduras salteadas.", 45.00, "Plato principal"),
            ("Flan casero", "Postre suave con caramelo preparado en casa.", 15.00, "Postre"),
            ("Limonada", "Limonada natural preparada al momento.", 10.00, "Bebida"),
            ("Mocochinchi", "Bebida tradicional de durazno seco y canela.", 12.00, "Bebida"),
        ]
        db.executemany(
            "INSERT INTO platos (nombre, descripcion, precio, categoria) VALUES (?, ?, ?, ?)",
            platos,
        )

    if db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        db.execute(
            "INSERT INTO usuarios (usuario, password) VALUES (?, ?)",
            ("admin", generate_password_hash("admin123")),
        )
    db.commit()


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "usuario_id" not in session:
            flash("Inicia sesión para ver las reservas.", "info")
            return redirect(url_for("login"))
        return view(**kwargs)

    return wrapped_view


def obtener_platos_disponibles():
    return get_db().execute(
        "SELECT * FROM platos WHERE disponible = 1 ORDER BY categoria, nombre"
    ).fetchall()


@app.route("/")
def inicio():
    platos = obtener_platos_disponibles()
    return render_template("index.html", platos=platos, hoy=date.today().isoformat())


@app.post("/reservar")
def reservar():
    nombre = request.form.get("nombre", "").strip()
    telefono = request.form.get("telefono", "").strip()
    fecha = request.form.get("fecha", "").strip()
    hora = request.form.get("hora", "").strip()
    personas_texto = request.form.get("personas", "").strip()

    try:
        personas = int(personas_texto)
        fecha_reserva = date.fromisoformat(fecha)
    except (TypeError, ValueError):
        flash("Revisa la fecha y la cantidad de personas.", "error")
        return redirect(url_for("inicio", _anchor="reservas"))

    if not nombre or not telefono or not hora:
        flash("Completa todos los datos de la reserva.", "error")
    elif fecha_reserva < date.today():
        flash("La fecha de reserva no puede estar en el pasado.", "error")
    elif personas < 1 or personas > 12:
        flash("La reserva debe ser para 1 a 12 personas.", "error")
    else:
        db = get_db()
        db.execute(
            """INSERT INTO reservas
               (nombre, telefono, fecha, hora, personas, creada_en)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (nombre, telefono, fecha, hora, personas, datetime.now().isoformat(timespec="seconds")),
        )
        db.commit()
        flash("¡Reserva registrada correctamente! Te esperamos.", "success")

    return redirect(url_for("inicio", _anchor="reservas"))


@app.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        password = request.form.get("password", "")
        cuenta = get_db().execute(
            "SELECT * FROM usuarios WHERE usuario = ?", (usuario,)
        ).fetchone()

        if cuenta is None or not check_password_hash(cuenta["password"], password):
            flash("Usuario o contraseña incorrectos.", "error")
        else:
            session.clear()
            session["usuario_id"] = cuenta["id"]
            session["usuario"] = cuenta["usuario"]
            return redirect(url_for("panel"))

    return render_template("login.html")


@app.route("/panel")
@login_required
def panel():
    reservas = get_db().execute(
        "SELECT * FROM reservas ORDER BY fecha ASC, hora ASC"
    ).fetchall()
    return render_template("panel.html", reservas=reservas)


@app.post("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("inicio"))


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(debug=True)
