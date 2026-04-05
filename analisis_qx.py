import pandas as pd
import unicodedata
import os
from datetime import time

# --- CAMBIO PARA LOCAL: Selección de archivo ---
def seleccionar_archivo():
    while True:
        file_name = input("Introduce el nombre o ruta del archivo Excel (ej: datos.xlsx): ").strip()
        if os.path.exists(file_name):
            return file_name
        else:
            print(f"❌ Error: El archivo '{file_name}' no se encuentra en esta carpeta.")

file_name = seleccionar_archivo()
df = pd.read_excel(file_name)

# --- LIMPIEZA DE DATOS (Tu lógica original corregida) ---
def limpiar_texto(texto):
    texto = str(texto).strip().lower()
    texto = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode('utf-8')
    return texto

df.columns = [limpiar_texto(col) for col in df.columns]

# Seleccionar columnas necesarias
# Nota: Asegúrate de que los nombres coincidan tras la limpieza (minúsculas y sin acentos)
columnas_requeridas = [
    'ingreso al quirofano',
    'salida del quirofano',
    'quirofano',
    'turno quirurgico'
]
df = df[columnas_requeridas]

# Limpiar turno quirurgico
df['turno quirurgico'] = df['turno quirurgico'].apply(limpiar_texto)

# ---- Convertir horas a minutos ----
def hora_a_minutos(valor):
    if pd.isna(valor):
        return None
    if isinstance(valor, pd.Timestamp):
        return valor.hour * 60 + valor.minute
    if isinstance(valor, time):
        return valor.hour * 60 + valor.minute
    try:
        # Maneja formatos tipo 'HH:MM'
        partes = str(valor).split(':')
        return int(partes[0]) * 60 + int(partes[1])
    except:
        return None

df['min_ingreso'] = df['ingreso al quirofano'].apply(hora_a_minutos)
df['min_salida'] = df['salida del quirofano'].apply(hora_a_minutos)

# Manejar cruce de medianoche
df.loc[(df['min_salida'] < df['min_ingreso']) & (df['min_salida'].notna()), 'min_salida'] += 24 * 60

# Calcular duración en horas
df['duracion_horas'] = df.apply(
    lambda x: (x['min_salida'] - x['min_ingreso']) / 60
    if pd.notna(x['min_ingreso']) and pd.notna(x['min_salida']) else 0,
    axis=1
)

# ---- AGRUPAR ----
resumen = df.groupby(['turno quirurgico', 'quirofano']).agg(
    usos=('quirofano', 'count'),
    total_horas=('duracion_horas', 'sum')
).reset_index()

# Orden de turnos
orden_turnos = ['matutino', 'vespertino', 'nocturno']

print("\n" + "="*30)
print("RESUMEN DE USO DE QUIRÓFANOS")
print("="*30 + "\n")

total_usos_general = 0
total_horas_general = 0

for turno in orden_turnos:
    data_turno = resumen[resumen['turno quirurgico'] == turno]
    if data_turno.empty:
        continue

    print(f"● {turno.upper()}:")
    total_turno_horas = 0
    total_turno_usos = 0

    for _, row in data_turno.iterrows():
        print(
            f"   Quirófano {row['quirofano']}: "
            f"{row['usos']} usos "
            f"– {row['total_horas']:.2f} horas"
        )
        total_turno_horas += row['total_horas']
        total_turno_usos += row['usos']

    print(f"   >> TOTAL {turno.upper()}: {total_turno_horas:.2f} horas, {total_turno_usos} usos\n")
    total_usos_general += total_turno_usos
    total_horas_general += total_turno_horas

print("-" * 30)
print(f"TOTAL GENERAL: {total_horas_general:.2f} horas, {total_usos_general} usos")
print("-" * 30)