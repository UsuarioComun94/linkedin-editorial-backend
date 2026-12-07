# LinkedIn Editorial Backend

API para gestionar el flujo editorial de publicaciones de LinkedIn: borradores, revisión de calidad, consulta de conocimiento y aprobación humana antes de publicar.

## Funcionalidades

- Búsqueda en una base de conocimiento editorial.
- Creación y almacenamiento de borradores.
- Evaluación de densidad estratégica, visibilidad, profundidad, CTA y riesgos de afirmaciones.
- Diagnósticos y recomendaciones accionables.
- Historial de publicaciones y decisiones de aprobación o rechazo.

No publica automáticamente en LinkedIn: la API gestiona el proceso editorial y sus estados.

## Arquitectura

Python, FastAPI, Pydantic y SQLite. `review_engine.py` contiene la lógica de evaluación; `database.py` gestiona la persistencia y `models.py` define los contratos de datos.

## Instalación local

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Activar el entorno virtual, copiar `.env.example` a `.env` y configurar `BACKEND_API_KEY` y `DATABASE_PATH`. No utilizar credenciales reales en archivos versionados.

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Documentación interactiva: `http://127.0.0.1:8000/docs`. Las operaciones protegidas requieren el encabezado `X-API-Key`.

## API

| Método y ruta | Función |
|---|---|
| `GET /health` | Estado del servicio |
| `POST /knowledge/search` | Buscar conocimiento editorial |
| `POST /posts/draft` | Crear borrador |
| `POST /posts/review` | Revisar publicación |
| `GET /posts` | Listar publicaciones |
| `GET /posts/{post_id}` | Consultar publicación |
| `POST /posts/{post_id}/approve` | Aprobar |
| `POST /posts/{post_id}/reject` | Rechazar |

[Contrato OpenAPI de integración](openapi_actions.json).

## Cambios v0.2

- Incorpora `strategic_density` y `visibility_diagnostics`.
- Evita bloquear solo por longitud cuando existe densidad estratégica.
- Devuelve razones y recomendaciones más específicas.
- Conserva los controles por ruido, afirmaciones riesgosas, falta de CTA, profundidad o contexto.

Comprobación de sintaxis: `python -m py_compile models.py review_engine.py`. Los diagnósticos editoriales no garantizan alcance ni rendimiento en LinkedIn. No se ha realizado una prueba de funcionamiento nueva al redactar este documento.
