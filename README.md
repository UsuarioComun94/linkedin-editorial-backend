# LinkedIn Editorial Backend v0.2 — changed files only

Reemplazar estos archivos en:
D:\Proyectos\linkedin_editorial_backend

Archivos modificados:
- models.py
- review_engine.py

Cambios:
- Agrega `strategic_density` al score.
- Agrega `visibility_diagnostics` a la respuesta.
- Hace el score de visibilidad más justo.
- No bloquea solo por longitud si el post tiene densidad estratégica.
- Devuelve razones y recomendaciones más accionables.
- Mantiene bloqueo si hay ruido, claims riesgosos, falta de CTA, falta de profundidad o falta de contexto semántico.

Después de reemplazar:
1. Detener uvicorn con CTRL+C.
2. Ejecutar:
   python -m py_compile models.py review_engine.py
3. Ejecutar:
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
4. Probar /posts/review nuevamente.
