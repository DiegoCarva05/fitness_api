# 💪 API REST — Evaluación y Recomendación de Rutinas de Ejercicio

API REST desarrollada con **Python + FastAPI + SQLite** para gestionar rutinas de ejercicio físico y recomendar la mejor según objetivos físicos.

## 🚀 Cómo ejecutar

```bash
pip install -r requirements.txt
py -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Abre en tu navegador: **http://127.0.0.1:8000**
Documentación automática: **http://127.0.0.1:8000/docs**

## 📌 Endpoints

| Método | URL | Descripción |
|--------|-----|-------------|
| POST | `/ejercicios` | Crear ejercicio |
| GET | `/ejercicios` | Listar ejercicios |
| GET | `/ejercicios/{id}` | Obtener ejercicio |
| PUT | `/ejercicios/{id}` | Actualizar ejercicio |
| DELETE | `/ejercicios/{id}` | Eliminar ejercicio |
| POST | `/rutinas` | Crear rutina |
| GET | `/rutinas` | Listar rutinas |
| GET | `/rutinas/{id}` | Obtener rutina |
| PUT | `/rutinas/{id}` | Actualizar rutina |
| DELETE | `/rutinas/{id}` | Eliminar rutina |
| POST | `/rutinas/{rutina_id}/ejercicios/{ejercicio_id}` | Agregar ejercicio a rutina |
| POST | `/comparar?id_rutina1=1&id_rutina2=2&objetivo=perder peso` | Comparar rutinas |

## 🎯 Objetivos disponibles para comparación
- `perder peso`
- `ganar músculo`
- `mejorar cardio`
- `flexibilidad`
- `bienestar general`
