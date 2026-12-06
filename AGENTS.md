# AGENTS.md

Reglas obligatorias para cualquier agente o colaborador que trabaje en este repositorio.

## 1. Objetivo del proyecto

Backend de una plataforma personal para gestionar, enriquecer y analizar un catalogo de
videojuegos. Debe permitir CRUD y filtrado, importacion idempotente desde Excel, enriquecimiento
con APIs externas y analiticas de backlog/almacenamiento/horas por genero, plataforma y matiz.

## 2. Arquitectura en capas (obligatoria)

| Capa | Responsabilidad | Prohibido |
|---|---|---|
| `app/api/v1/` | Rutas HTTP, validacion de entrada, dependencias, status codes | SQLAlchemy, llamadas HTTP externas, reglas de negocio |
| `app/services/` | Casos de uso, reglas de negocio, orquestacion | Consultas SQL directas, clientes HTTP concretos |
| `app/repositories/` | Acceso a BD y consultas SQLAlchemy | HTTP, reglas de negocio |
| `app/integrations/` | Clientes HTTP externos aislados (timeouts, errores, cache, Protocol) | SQL, acceso a BD |
| `app/models/` | Modelos relacionales SQLAlchemy | Esquemas Pydantic |
| `app/schemas/` | Esquemas Pydantic de validacion/serializacion | Modelos SQLAlchemy |
| `app/core/` | Configuracion, sesion de BD, utilidades transversales | Logica de dominio |

Direccion de dependencias permitida: `api -> services -> repositories / integrations`.
Nunca al contrario. `models` no importa `schemas`.

## 3. Reglas de codigo

- Python 3.12 con `type hints` explicitos en todo el codigo.
- Usa `Enum` para catalogos controlados: plataforma, tienda/formato, estado de interes, matiz.
- Clauses de guarda y *early returns*; evita `else` anidados.
- Funciones pequenas y de responsabilidad unica.
- No comentarios obvios; solo los que aporten contexto no evidente.
- Configuracion sensible/externa (BD, API keys, timeouts) solo via `pydantic-settings` + `.env`.
  Nunca hardcodear secretos ni credenciales.
- Consultas siempre paginadas y filtrables. Indices en `status`, `is_installed`, `platform`,
  `nuance`.
- Trazabilidad externa (`source`, `external_id`, `verified_at`) sin sobrescribir datos personales
  del usuario.

## 4. Flujo de trabajo (obligatorio)

1. **Plan**: describir el cambio y su alcance.
2. **Aprobacion**: esperar consentimiento explicito del usuario antes de modificar archivos.
3. **Implementacion por fases**: nunca cambios grandes de una sola vez.
4. **Verificacion**: `ruff`, `mypy` y `pytest` en verde.
5. **Git**: rama `feat/phase-N-*`, commits convencionales, un PR por fase hacia `main`.
6. **Checklist**: actualizar `PROJECT_PLAN.md` (fase actual `[~]`, terminadas `[x]`).

No se hace `commit`, `push` ni PR sin peticion explicita del usuario.

## 5. Comandos

```bash
uv sync
uv run uvicorn app.main:app --reload
uv run alembic upgrade head
uv run alembic downgrade base
uv run python -m app.db.seed
uv run ruff check .
uv run ruff format .
uv run mypy app
uv run pytest
docker compose up -d
```

Nota Windows: si `uv` no esta en el PATH, usar
`C:\Users\<usuario>\AppData\Roaming\Python\Python312\Scripts\uv.exe`.

Nota Docker: el contenedor expone PostgreSQL en `localhost:5433` para evitar conflictos con
instalaciones locales en `5432`; `DATABASE_URL` debe apuntar a ese puerto.

## 6. Variables de entorno

Copiar `.env.example` a `.env` y rellenar las claves. `.env` nunca se versiona.
Variables principales: `DATABASE_URL`, `RAWG_API_KEY`, `RAWG_BASE_URL`, `HTTP_TIMEOUT_SECONDS`.

## 7. Referencia de estado

El estado de las fases y su checklist vive en `PROJECT_PLAN.md`. Consultarlo antes de empezar.
