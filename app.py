from flask import Flask, render_template, request, redirect, flash
from database.conexion import conectar

app = Flask(__name__)

app.secret_key = "bargestion123"

@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form["correo"]
        contrasena = request.form["contrasena"]

        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute(
            "SELECT * FROM usuarios WHERE correo=%s AND contrasena=%s",
            (correo, contrasena)
        )

        usuario = cursor.fetchone()

        cursor.close()
        conexion.close()

        if usuario:
            return redirect("/productos")

        flash("Correo o contraseña incorrectos")

    return render_template("login.html")

@app.route("/productos")
def productos():

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("SELECT * FROM productos")

    productos = cursor.fetchall()

    cursor.close()
    conexion.close()

    return render_template("productos.html", productos=productos)

@app.route("/nuevo_producto")

def nuevo_producto():
    
    return render_template("nuevo_producto.html")


@app.route("/guardar_producto", methods=["POST"])
def guardar_producto():

    nombre = request.form["nombre"]
    descripcion = request.form["descripcion"]
    precio = request.form["precio"]
    stock = request.form["stock"]
    categoria = request.form["categoria"]

    conexion = conectar()
    cursor = conexion.cursor()

    sql = """
    INSERT INTO productos
    (nombre, descripcion, precio, stock, categoria)
    VALUES (%s,%s,%s,%s,%s)
    """

    valores = (
        nombre,
        descripcion,
        precio,
        stock,
        categoria
    )

    cursor.execute(sql, valores)

    conexion.commit()

    cursor.close()
    conexion.close()
    
    flash("Producto registrado correctamente")

    return redirect("/productos")


@app.route("/editar_producto/<id>")
def editar_producto(id):

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute(
        "SELECT * FROM productos WHERE id_producto = %s",
        (id,)
    )

    producto = cursor.fetchone()

    print("ID recibido:", id)
    print("Producto encontrado:", producto)

    cursor.close()
    conexion.close()

    return render_template(
        "editar_producto.html",
        producto=producto
    )


@app.route("/actualizar_producto/<id>", methods=["POST"])
def actualizar_producto(id):

    nombre = request.form["nombre"]
    descripcion = request.form["descripcion"]
    precio = request.form["precio"]
    stock = request.form["stock"]
    categoria = request.form["categoria"]

    conexion = conectar()
    cursor = conexion.cursor()

    sql = """
    UPDATE productos
    SET nombre=%s,
        descripcion=%s,
        precio=%s,
        stock=%s,
        categoria=%s
    WHERE id_producto=%s
    """

    valores = (
        nombre,
        descripcion,
        precio,
        stock,
        categoria,
        id
    )
    
    cursor.execute(sql, valores)

    conexion.commit()

    cursor.close()
    conexion.close()
    
    flash("Producto actualizado correctamente")

    return redirect("/productos")

@app.route("/eliminar_producto/<id>")
def eliminar_producto(id):

    conexion = conectar()
    cursor = conexion.cursor()

    sql = """
    DELETE FROM productos
    WHERE id_producto=%s
    """

    cursor.execute(sql, (id,))

    conexion.commit()

    cursor.close()
    conexion.close()
    
    flash("Producto eliminado correctamente")

    return redirect("/productos")

if __name__ == "__main__":
    app.run(debug=True)