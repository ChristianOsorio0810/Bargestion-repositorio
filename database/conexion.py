
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

def conectar():
    configuracion = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "bargestion")
    }

    certificado = os.getenv("DB_SSL_CA")

    if certificado:
        configuracion["ssl_ca"] = certificado
        configuracion["ssl_verify_cert"] = True
        configuracion["ssl_verify_identity"] = True

    return mysql.connector.connect(**configuracion)
