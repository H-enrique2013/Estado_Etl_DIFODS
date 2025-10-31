from flask import Flask, render_template, jsonify, request
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
import os

# === Cargar variables de entorno ===
load_dotenv()

app = Flask(__name__)

# Leer URL desde .env
sheet_id = os.getenv("SHEET_ID")
gid = os.getenv("SHEET_GID")

SHEET_URL  = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&gid={gid}"
# ============================
# FUNCIÓN: Cargar y transformar datos
# ============================
def cargar_datos():
    """Lee Google Sheets y agrega columnas derivadas."""
    df = pd.read_csv(SHEET_URL, dtype=str, encoding="utf-8", on_bad_lines="skip")
    df.columns = df.columns.str.strip()

    # Convertir columnas tipo fecha
    for col in df.columns:
        if 'fecha' in col.lower():
            df[col] = pd.to_datetime(df[col], errors='coerce')

   
    # Crear columnas derivadas si existe FECHAFIN_DIFODS
    if "FECHAFIN_DIFODS" in df.columns:
        df["FECHA_SOLO"] = df["FECHAFIN_DIFODS"].dt.strftime("%d/%m/%Y")
        df["HORA_SOLO"] = df["FECHAFIN_DIFODS"].dt.strftime("%H:%M:%S")
        df["TURNO"] = df["FECHAFIN_DIFODS"].dt.hour.apply(lambda h: "Mañana" if pd.notna(h) and h < 12 else "Tarde")

    return df


# ============================
# RUTA PRINCIPAL
# ============================
@app.route('/')
def home():
    """Carga la tabla completa para mostrar en el dashboard."""
    try:
        df = cargar_datos()
        columnas = df.columns.tolist()
        tabla = df.to_dict(orient='records')
        return render_template('home.html', columnas=columnas, tabla=tabla)
    except Exception as e:
        return f"<h3 style='color:red;'>Error al cargar datos: {e}</h3>"


# ============================
# ENDPOINT: Filtrar dinámicamente
# ============================
@app.route('/filtrarestadoetl', methods=['POST'])
def filtrar_estado_etl():

    try:
        # === 1. Leer parámetros (acepta JSON, form-data o querystring) ===
        data = request.get_json(force=False, silent=True) or request.form or request.args
        # Eliminar comillas accidentales
        fecha_filtro = str(data.get('fecha')).replace('"', '').strip()
        turno_filtro = str(data.get('turno')).replace('"', '').strip()


        print("🟢 Datos recibidos desde el cliente:")
        print("Fecha:", fecha_filtro, "| Turno:", turno_filtro)

        if not fecha_filtro or not turno_filtro:
            print("❌ Faltan parámetros")
            return jsonify({"error": "Debe proporcionar 'fecha' y 'turno'"}), 400

        # === 2. Cargar datos desde Google Sheets ===
        df = cargar_datos()

        # === 3. Limpiar nombres de columnas ===
        df.columns = df.columns.str.strip().str.upper()

        print("📋 Columnas detectadas:", list(df.columns))

        # === 4. Validar columnas necesarias ===
        columnas_necesarias = {"FECHA_SOLO", "TURNO", "ESTADO", "ID"}
        faltantes = columnas_necesarias - set(df.columns)
        if faltantes:
            print("❌ Faltan columnas:", faltantes)
            return jsonify({"error": f"Faltan columnas: {', '.join(faltantes)}"}), 400

        # === 5. Limpieza de datos ===
        df["FECHA_SOLO"] = df["FECHA_SOLO"].astype(str).str.strip()
        df["TURNO"] = df["TURNO"].astype(str).str.strip()
        df["ESTADO"] = df["ESTADO"].astype(str).str.strip()

        # === 6. Normalizar formato de fecha ===
        # Si viene con "-" → 2025-10-31  → convertir a "31/10/2025"
        try:
            if "-" in fecha_filtro:
                fecha_formateada = datetime.strptime(fecha_filtro, "%Y-%m-%d").strftime("%d/%m/%Y")
            else:
                # Si ya viene en dd/mm/yyyy, dejar igual
                fecha_formateada = fecha_filtro.strip()
        except Exception as e:
            print("❌ Error de formato de fecha:", e)
            return jsonify({"error": "Formato de fecha inválido"}), 400

        print("📅 Fecha formateada:", fecha_formateada)

        # === 7. Aplicar filtro tolerante ===
        df_filtrado = df[
            df["FECHA_SOLO"].str.contains(fecha_formateada, na=False) &
            (df["TURNO"].str.lower() == turno_filtro.lower().strip()) &
            (df["ESTADO"] == "4")
        ]

        print(f"✅ Registros encontrados: {len(df_filtrado)}")
        if len(df_filtrado) > 0:
            print(df_filtrado.head())

        # === 8. Seleccionar solo columnas requeridas ===
        columnas_finales = ["ID", "ESTADO", "FECHA_SOLO", "TURNO"]
        df_final = df_filtrado[columnas_finales].copy()

        return jsonify(df_final.to_dict(orient='records'))

    except Exception as e:
        print("💥 Error interno:", e)
        return jsonify({"error": str(e)}), 500




# ============================
# MAIN
# ============================
if __name__ == '__main__':
    app.run(debug=True)
