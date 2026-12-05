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

from decimal import Decimal, InvalidOperation


@app.route("/ventas", methods=["GET", "POST"])
def ventas():
    conexion = None
    cursor = None

    try:
        conexion = conectar()

        if request.method == "POST":
            conexion.start_transaction()
            cursor = conexion.cursor()

            # Leer productos actuales desde MySQL.
            cursor.execute("""
                SELECT id_producto, nombre, precio, stock
                FROM productos
                ORDER BY nombre
                FOR UPDATE
            """)
            productos_db = cursor.fetchall()

            lineas = []
            total = Decimal("0.00")

            # Validar cantidades y existencias.
            for producto in productos_db:
                id_producto, nombre, precio, stock = producto
                campo = f"cantidad_{id_producto}"
                cantidad_texto = request.form.get(campo, "0").strip()

                try:
                    cantidad = int(cantidad_texto or "0")
                except ValueError:
                    raise ValueError(
                        f"La cantidad de {nombre} no es válida."
                    )

                if cantidad < 0:
                    raise ValueError(
                        f"La cantidad de {nombre} no puede ser negativa."
                    )

                if cantidad == 0:
                    continue

                if cantidad > stock:
                    raise ValueError(
                        f"Stock insuficiente para {nombre}. "
                        f"Disponible: {stock}."
                    )

                precio_unitario = Decimal(str(precio))
                subtotal = precio_unitario * cantidad
                total += subtotal

                lineas.append((
                    id_producto,
                    nombre,
                    cantidad,
                    precio_unitario,
                    subtotal
                ))

            if not lineas:
                raise ValueError(
                    "Selecciona al menos un producto con cantidad mayor que cero."
                )

            # Crear la venta.
            cursor.execute(
                "INSERT INTO ventas (total) VALUES (%s)",
                (total,)
            )
            id_venta = cursor.lastrowid

            # Guardar los detalles y descontar el stock.
            for linea in lineas:
                id_producto, nombre, cantidad, precio, subtotal = linea

                cursor.execute("""
                    INSERT INTO detalle_venta
                    (id_venta, id_producto, cantidad,
                     precio_unitario, subtotal)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    id_venta,
                    id_producto,
                    cantidad,
                    precio,
                    subtotal
                ))

                cursor.execute("""
                    UPDATE productos
                    SET stock = stock - %s
                    WHERE id_producto = %s AND stock >= %s
                """, (cantidad, id_producto, cantidad))

                if cursor.rowcount != 1:
                    raise ValueError(
                        f"No se pudo actualizar el stock de {nombre}."
                    )

            conexion.commit()
            flash(
                f"Venta #{id_venta} registrada. Total: ${total:,.2f}"
            )
            return redirect("/ventas")

        # Mostrar productos disponibles para vender.
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT id_producto, nombre, precio, stock
            FROM productos
            ORDER BY nombre
        """)
        productos = cursor.fetchall()

        return render_template("ventas.html", productos=productos)

    except (ValueError, InvalidOperation) as error:
        if conexion:
            conexion.rollback()
        flash(str(error))
        return redirect("/ventas")

    except Exception as error:
        if conexion:
            conexion.rollback()
        print("Error al registrar venta:", error)
        flash("No se pudo registrar la venta. No se guardaron los cambios.")
        return redirect("/ventas")

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

@app.route("/historial_ventas")
def historial_ventas():
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id_venta, fecha_venta, total
            FROM ventas
            ORDER BY id_venta DESC
        """)

        ventas_registradas = cursor.fetchall()

        return render_template(
            "historial_ventas.html",
            ventas=ventas_registradas
        )

    except Exception as error:
        print("Error al consultar el historial:", error)
        flash("No se pudo cargar el historial de ventas.")
        return redirect("/ventas")

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()

@app.route("/detalle_venta/<int:id_venta>")
def detalle_venta(id_venta):
    conexion = None
    cursor = None

    try:
        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT id_venta, fecha_venta, total
            FROM ventas
            WHERE id_venta = %s
        """, (id_venta,))

        venta = cursor.fetchone()

        if not venta:
            flash("La venta solicitada no existe.")
            return redirect("/historial_ventas")

        cursor.execute("""
            SELECT p.nombre, d.cantidad,
                   d.precio_unitario, d.subtotal
            FROM detalle_venta d
            JOIN productos p
                ON d.id_producto = p.id_producto
            WHERE d.id_venta = %s
            ORDER BY d.id_detalle
        """, (id_venta,))

        detalles = cursor.fetchall()

        return render_template(
            "detalle_venta.html",
            venta=venta,
            detalles=detalles
        )

    except Exception as error:
        print("Error al consultar el detalle:", error)
        flash("No se pudo cargar el detalle de la venta.")
        return redirect("/historial_ventas")

    finally:
        if cursor:
            cursor.close()
        if conexion:
            conexion.close()
@app.route("/reportes")
def reportes():
    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        SELECT
            COALESCE(SUM(total), 0)
        FROM ventas
        WHERE DATE(fecha_venta) = CURDATE()
    """)
    ventas_hoy = cursor.fetchone()[0]

    cursor.execute("""
        SELECT
            COALESCE(SUM(total), 0)
        FROM ventas
        WHERE YEARWEEK(fecha_venta, 1) = YEARWEEK(CURDATE(), 1)
    """)
    ventas_semana = cursor.fetchone()[0]

    cursor.execute("""
        SELECT
            COALESCE(SUM(total), 0)
        FROM ventas
        WHERE YEAR(fecha_venta) = YEAR(CURDATE())
          AND MONTH(fecha_venta) = MONTH(CURDATE())
    """)
    ventas_mes = cursor.fetchone()[0]
    cursor.execute("""
        SELECT
            p.nombre,
            SUM(d.cantidad) AS unidades_vendidas,
            SUM(d.subtotal) AS ingresos
        FROM detalle_venta d
        INNER JOIN productos p
            ON d.id_producto = p.id_producto
        GROUP BY p.id_producto, p.nombre
        ORDER BY unidades_vendidas DESC
        LIMIT 10
    """)

    
    productos_vendidos = cursor.fetchall()

    cursor.execute("""
        SELECT
            DATE(fecha_venta) AS dia,
            SUM(total) AS ingresos
        FROM ventas
        WHERE fecha_venta >= CURDATE() - INTERVAL 6 DAY
          AND fecha_venta < CURDATE() + INTERVAL 1 DAY
        GROUP BY DATE(fecha_venta)
        ORDER BY dia
    """)

    ventas_diarias = cursor.fetchall()

    cursor.close()
    conexion.close()

    
    return render_template(
        "reportes.html",
        ventas_hoy=ventas_hoy,
        ventas_semana=ventas_semana,
        ventas_mes=ventas_mes,
        productos_vendidos=productos_vendidos,
        ventas_diarias=ventas_diarias
    )


       
if __name__ == "__main__":
    app.run(debug=True)