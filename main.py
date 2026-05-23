from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional, List
import sqlite3
import os

# ── Configuración de la app ──────────────────────────────────────────────────
app = FastAPI(
    title="💪 API Fitness — Rutinas de Ejercicio",
    description="""
API REST para gestionar rutinas de ejercicio físico y recomendar la mejor según tus objetivos.

## Ejercicios
Puedes **crear, leer, actualizar y eliminar** ejercicios con sus atributos.

## Rutinas
Puedes **crear y gestionar** rutinas que agrupan ejercicios.

## Comparación
Puedes **comparar dos rutinas** y obtener una recomendación según tu objetivo físico.
    """,
    version="1.0.0"
)

# ── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Interfaz web ─────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def home():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))

# ── Base de datos ─────────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect("fitness.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ejercicios (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre          TEXT    NOT NULL,
            tipo            TEXT    NOT NULL,
            duracion_min    INTEGER NOT NULL DEFAULT 30,
            calorias        INTEGER NOT NULL DEFAULT 200,
            intensidad      INTEGER NOT NULL DEFAULT 5,
            fuerza          INTEGER NOT NULL DEFAULT 5,
            cardio          INTEGER NOT NULL DEFAULT 5,
            flexibilidad    INTEGER NOT NULL DEFAULT 5,
            descripcion     TEXT    DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS rutinas (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre      TEXT    NOT NULL,
            objetivo    TEXT    NOT NULL,
            dias_semana INTEGER NOT NULL DEFAULT 3,
            descripcion TEXT    DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS rutina_ejercicios (
            rutina_id   INTEGER,
            ejercicio_id INTEGER,
            FOREIGN KEY(rutina_id)    REFERENCES rutinas(id),
            FOREIGN KEY(ejercicio_id) REFERENCES ejercicios(id)
        )
    """)
    conn.commit()
    conn.close()

init_db()

# ── Modelos ───────────────────────────────────────────────────────────────────
class EjercicioBase(BaseModel):
    nombre:       str
    tipo:         str
    duracion_min: int = 30
    calorias:     int = 200
    intensidad:   int = 5
    fuerza:       int = 5
    cardio:       int = 5
    flexibilidad: int = 5
    descripcion:  str = ""

class EjercicioResp(EjercicioBase):
    id: int

class RutinaBase(BaseModel):
    nombre:      str
    objetivo:    str
    dias_semana: int = 3
    descripcion: str = ""

class RutinaResp(RutinaBase):
    id: int
    ejercicios: List[EjercicioResp] = []

def row_to_dict(row):
    return dict(row) if row else None

def get_ejercicios_de_rutina(conn, rutina_id):
    rows = conn.execute("""
        SELECT e.* FROM ejercicios e
        JOIN rutina_ejercicios re ON e.id = re.ejercicio_id
        WHERE re.rutina_id = ?
    """, (rutina_id,)).fetchall()
    return [row_to_dict(r) for r in rows]

# ════════════════════════════════════════════════════════════════════════════
# CRUD EJERCICIOS
# ════════════════════════════════════════════════════════════════════════════

@app.post("/ejercicios", response_model=EjercicioResp, tags=["Ejercicios"], summary="Crear ejercicio")
def crear_ejercicio(e: EjercicioBase):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO ejercicios (nombre,tipo,duracion_min,calorias,intensidad,fuerza,cardio,flexibilidad,descripcion) VALUES (?,?,?,?,?,?,?,?,?)",
        (e.nombre, e.tipo, e.duracion_min, e.calorias, e.intensidad, e.fuerza, e.cardio, e.flexibilidad, e.descripcion)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM ejercicios WHERE id=?", (cur.lastrowid,)).fetchone()
    conn.close()
    return row_to_dict(row)

@app.get("/ejercicios", response_model=List[EjercicioResp], tags=["Ejercicios"], summary="Listar ejercicios")
def listar_ejercicios():
    conn = get_db()
    rows = conn.execute("SELECT * FROM ejercicios").fetchall()
    conn.close()
    return [row_to_dict(r) for r in rows]

@app.get("/ejercicios/{id}", response_model=EjercicioResp, tags=["Ejercicios"], summary="Obtener ejercicio por ID")
def obtener_ejercicio(id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM ejercicios WHERE id=?", (id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, f"Ejercicio {id} no encontrado")
    return row_to_dict(row)

@app.put("/ejercicios/{id}", response_model=EjercicioResp, tags=["Ejercicios"], summary="Actualizar ejercicio")
def actualizar_ejercicio(id: int, e: EjercicioBase):
    conn = get_db()
    if not conn.execute("SELECT id FROM ejercicios WHERE id=?", (id,)).fetchone():
        conn.close(); raise HTTPException(404, f"Ejercicio {id} no encontrado")
    conn.execute(
        "UPDATE ejercicios SET nombre=?,tipo=?,duracion_min=?,calorias=?,intensidad=?,fuerza=?,cardio=?,flexibilidad=?,descripcion=? WHERE id=?",
        (e.nombre, e.tipo, e.duracion_min, e.calorias, e.intensidad, e.fuerza, e.cardio, e.flexibilidad, e.descripcion, id)
    )
    conn.commit()
    row = conn.execute("SELECT * FROM ejercicios WHERE id=?", (id,)).fetchone()
    conn.close()
    return row_to_dict(row)

@app.delete("/ejercicios/{id}", tags=["Ejercicios"], summary="Eliminar ejercicio")
def eliminar_ejercicio(id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM ejercicios WHERE id=?", (id,)).fetchone()
    if not row:
        conn.close(); raise HTTPException(404, f"Ejercicio {id} no encontrado")
    conn.execute("DELETE FROM rutina_ejercicios WHERE ejercicio_id=?", (id,))
    conn.execute("DELETE FROM ejercicios WHERE id=?", (id,))
    conn.commit(); conn.close()
    return {"mensaje": f"Ejercicio '{row['nombre']}' eliminado correctamente"}

# ════════════════════════════════════════════════════════════════════════════
# CRUD RUTINAS
# ════════════════════════════════════════════════════════════════════════════

@app.post("/rutinas", response_model=RutinaResp, tags=["Rutinas"], summary="Crear rutina")
def crear_rutina(r: RutinaBase):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO rutinas (nombre,objetivo,dias_semana,descripcion) VALUES (?,?,?,?)",
        (r.nombre, r.objetivo, r.dias_semana, r.descripcion)
    )
    conn.commit()
    row = row_to_dict(conn.execute("SELECT * FROM rutinas WHERE id=?", (cur.lastrowid,)).fetchone())
    row["ejercicios"] = []
    conn.close()
    return row

@app.get("/rutinas", response_model=List[RutinaResp], tags=["Rutinas"], summary="Listar rutinas")
def listar_rutinas():
    conn = get_db()
    rows = conn.execute("SELECT * FROM rutinas").fetchall()
    result = []
    for r in rows:
        d = row_to_dict(r)
        d["ejercicios"] = get_ejercicios_de_rutina(conn, d["id"])
        result.append(d)
    conn.close()
    return result

@app.get("/rutinas/{id}", response_model=RutinaResp, tags=["Rutinas"], summary="Obtener rutina por ID")
def obtener_rutina(id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM rutinas WHERE id=?", (id,)).fetchone()
    if not row:
        conn.close(); raise HTTPException(404, f"Rutina {id} no encontrada")
    d = row_to_dict(row)
    d["ejercicios"] = get_ejercicios_de_rutina(conn, id)
    conn.close()
    return d

@app.put("/rutinas/{id}", response_model=RutinaResp, tags=["Rutinas"], summary="Actualizar rutina")
def actualizar_rutina(id: int, r: RutinaBase):
    conn = get_db()
    if not conn.execute("SELECT id FROM rutinas WHERE id=?", (id,)).fetchone():
        conn.close(); raise HTTPException(404, f"Rutina {id} no encontrada")
    conn.execute(
        "UPDATE rutinas SET nombre=?,objetivo=?,dias_semana=?,descripcion=? WHERE id=?",
        (r.nombre, r.objetivo, r.dias_semana, r.descripcion, id)
    )
    conn.commit()
    d = row_to_dict(conn.execute("SELECT * FROM rutinas WHERE id=?", (id,)).fetchone())
    d["ejercicios"] = get_ejercicios_de_rutina(conn, id)
    conn.close()
    return d

@app.delete("/rutinas/{id}", tags=["Rutinas"], summary="Eliminar rutina")
def eliminar_rutina(id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM rutinas WHERE id=?", (id,)).fetchone()
    if not row:
        conn.close(); raise HTTPException(404, f"Rutina {id} no encontrada")
    conn.execute("DELETE FROM rutina_ejercicios WHERE rutina_id=?", (id,))
    conn.execute("DELETE FROM rutinas WHERE id=?", (id,))
    conn.commit(); conn.close()
    return {"mensaje": f"Rutina '{row['nombre']}' eliminada correctamente"}

@app.post("/rutinas/{rutina_id}/ejercicios/{ejercicio_id}", tags=["Rutinas"], summary="Agregar ejercicio a rutina")
def agregar_ejercicio_a_rutina(rutina_id: int, ejercicio_id: int):
    conn = get_db()
    if not conn.execute("SELECT id FROM rutinas WHERE id=?", (rutina_id,)).fetchone():
        conn.close(); raise HTTPException(404, "Rutina no encontrada")
    if not conn.execute("SELECT id FROM ejercicios WHERE id=?", (ejercicio_id,)).fetchone():
        conn.close(); raise HTTPException(404, "Ejercicio no encontrado")
    existe = conn.execute(
        "SELECT 1 FROM rutina_ejercicios WHERE rutina_id=? AND ejercicio_id=?", (rutina_id, ejercicio_id)
    ).fetchone()
    if existe:
        conn.close(); raise HTTPException(400, "El ejercicio ya está en esta rutina")
    conn.execute("INSERT INTO rutina_ejercicios (rutina_id,ejercicio_id) VALUES (?,?)", (rutina_id, ejercicio_id))
    conn.commit()
    d = row_to_dict(conn.execute("SELECT * FROM rutinas WHERE id=?", (rutina_id,)).fetchone())
    d["ejercicios"] = get_ejercicios_de_rutina(conn, rutina_id)
    conn.close()
    return d

# ════════════════════════════════════════════════════════════════════════════
# COMPARACIÓN Y RECOMENDACIÓN
# ════════════════════════════════════════════════════════════════════════════

def calcular_puntaje(rutina: dict, ejercicios: list, objetivo: str) -> dict:
    if not ejercicios:
        return {"total": 0, "calorias": 0, "fuerza": 0, "cardio": 0, "flexibilidad": 0, "intensidad": 0}

    avg = lambda campo: sum(e[campo] for e in ejercicios) / len(ejercicios)
    total_cal   = sum(e["calorias"] * e["duracion_min"] / 30 for e in ejercicios)
    avg_fuerza  = avg("fuerza")
    avg_cardio  = avg("cardio")
    avg_flex    = avg("flexibilidad")
    avg_int     = avg("intensidad")
    dias        = rutina["dias_semana"]

    # Pesos según objetivo
    pesos = {
        "perder peso":     {"calorias": 0.40, "cardio": 0.30, "fuerza": 0.15, "flexibilidad": 0.10, "dias": 0.05},
        "ganar músculo":   {"calorias": 0.10, "cardio": 0.10, "fuerza": 0.50, "flexibilidad": 0.10, "dias": 0.20},
        "mejorar cardio":  {"calorias": 0.20, "cardio": 0.50, "fuerza": 0.10, "flexibilidad": 0.10, "dias": 0.10},
        "flexibilidad":    {"calorias": 0.05, "cardio": 0.15, "fuerza": 0.10, "flexibilidad": 0.60, "dias": 0.10},
        "bienestar general":{"calorias": 0.20, "cardio": 0.25, "fuerza": 0.25, "flexibilidad": 0.20, "dias": 0.10},
    }
    p = pesos.get(objetivo.lower(), pesos["bienestar general"])

    score = (
        (total_cal / 100)   * p["calorias"] +
        avg_cardio          * p["cardio"]   +
        avg_fuerza          * p["fuerza"]   +
        avg_flex            * p["flexibilidad"] +
        dias                * p["dias"]
    )

    return {
        "total":        round(score, 2),
        "calorias_total": round(total_cal, 1),
        "fuerza_avg":   round(avg_fuerza, 1),
        "cardio_avg":   round(avg_cardio, 1),
        "flexibilidad_avg": round(avg_flex, 1),
        "intensidad_avg":   round(avg_int, 1),
    }


@app.post("/comparar", tags=["Comparación"], summary="Comparar dos rutinas y recomendar la mejor")
def comparar_rutinas(id_rutina1: int, id_rutina2: int, objetivo: str = "bienestar general"):
    """
    Compara dos rutinas según un objetivo físico y recomienda la mejor.

    ## Objetivos disponibles
    - **perder peso** — prioriza calorías quemadas y cardio
    - **ganar músculo** — prioriza fuerza y frecuencia semanal
    - **mejorar cardio** — prioriza cardio y resistencia
    - **flexibilidad** — prioriza flexibilidad y movilidad
    - **bienestar general** — balance entre todos los atributos
    """
    conn = get_db()
    r1_row = conn.execute("SELECT * FROM rutinas WHERE id=?", (id_rutina1,)).fetchone()
    r2_row = conn.execute("SELECT * FROM rutinas WHERE id=?", (id_rutina2,)).fetchone()

    if not r1_row: conn.close(); raise HTTPException(404, f"Rutina {id_rutina1} no encontrada")
    if not r2_row: conn.close(); raise HTTPException(404, f"Rutina {id_rutina2} no encontrada")
    if id_rutina1 == id_rutina2: conn.close(); raise HTTPException(400, "Debes comparar dos rutinas diferentes")

    r1 = row_to_dict(r1_row)
    r2 = row_to_dict(r2_row)
    e1 = get_ejercicios_de_rutina(conn, id_rutina1)
    e2 = get_ejercicios_de_rutina(conn, id_rutina2)
    conn.close()

    p1 = calcular_puntaje(r1, e1, objetivo)
    p2 = calcular_puntaje(r2, e2, objetivo)

    if p1["total"] > p2["total"]:
        recomendada, otra = r1, r2
        puntaje_rec, puntaje_otra = p1, p2
    elif p2["total"] > p1["total"]:
        recomendada, otra = r2, r1
        puntaje_rec, puntaje_otra = p2, p1
    else:
        return {
            "resultado": "EMPATE",
            "objetivo": objetivo,
            "puntaje_rutina1": p1,
            "puntaje_rutina2": p2,
            "resumen": f"Ambas rutinas obtienen el mismo puntaje para el objetivo '{objetivo}'. Cualquiera es igual de efectiva.",
        }

    resumen = (
        f"Para el objetivo '{objetivo}', se recomienda '{recomendada['nombre']}' "
        f"con un puntaje de {puntaje_rec['total']} vs {puntaje_otra['total']} de '{otra['nombre']}'. "
        f"Esta rutina destaca por su promedio de cardio ({puntaje_rec['cardio_avg']}), "
        f"fuerza ({puntaje_rec['fuerza_avg']}) y un total de {puntaje_rec['calorias_total']} calorías estimadas."
    )

    return {
        "resultado": "RECOMENDACIÓN",
        "objetivo": objetivo,
        "recomendada": recomendada["nombre"],
        "descartada":  otra["nombre"],
        "puntaje_recomendada": puntaje_rec,
        "puntaje_descartada":  puntaje_otra,
        "resumen": resumen,
        "detalle_recomendada": recomendada,
        "detalle_descartada":  otra,
    }
