from fastapi import FastAPI, Query
import pandas as pd
import mysql.connector
import datetime
from sklearn.linear_model import LinearRegression

app = FastAPI()

def conectar_db():
    return mysql.connector.connect(
        host="127.0.0.1",
        user="root",
        password="",
        database="PrecioVerdadero"
    )

@app.get("/")
def home():
    return {"msg": "API de predicción funcionando correctamente"}

@app.get("/predecir_precio")
def predecir_precio(
    id_producto: int,
    fecha_objetivo: str = Query(..., pattern=r"\d{4}-\d{2}-\d{2}")
):
    conn = conectar_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT hp.fecha, hp.precio, p.nombre AS nombre_producto
        FROM historial_productos hp
        JOIN usuario_productos up ON up.id = hp.id_usuario_producto
        JOIN productos p ON p.id = up.id_producto
        WHERE up.id_producto = %s
        ORDER BY hp.fecha ASC
    """, (id_producto,))
    
    datos = cursor.fetchall()
    cursor.close()
    conn.close()

    if len(datos) < 2:
        return {"error": "No hay suficientes datos para ese producto"}

    df = pd.DataFrame(datos)
    nombre_producto = datos[0]["nombre_producto"]
    df["fecha"] = pd.to_datetime(df["fecha"]).map(pd.Timestamp.toordinal)

    X = df[["fecha"]]
    y = df["precio"]

    modelo = LinearRegression()
    modelo.fit(X, y)

    fecha_pred = datetime.datetime.strptime(fecha_objetivo, "%Y-%m-%d").toordinal()
    precio_predicho = modelo.predict([[fecha_pred]])

    return {
        "id_producto": id_producto,
        "nombre_producto": nombre_producto,
        "fecha_objetivo": fecha_objetivo,
        "cantidad_datos_usados": len(df),
        "precio_predicho": round(precio_predicho[0], 2)
    }
