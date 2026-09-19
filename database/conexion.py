import mysql.connector

def conectar():
    conexion = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Osorio1025.",
        database="bargestion"
    )
    return conexion