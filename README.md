# VideoGame Repository API

Backend personal para gestionar, enriquecer y analizar un catálogo de videojuegos.
Arquitectura en capas desacoplada (API -> services -> repositories/integrations) pensada para
escalar en registros y funcionalidades.

## Stack

- Python 3.12 + [uv](https://docs.astral.sh/uv/)
- FastAPI (async) + Uvicorn
- SQLAlchemy 2.0 async + asyncpg + PostgreSQL 16 (Docker)
- Alembic (migraciones)
- Pydantic v2 + pydantic-settings
- httpx (clientes externos), openpyxl (Excel)
- pytest + pytest-asyncio, ruff, mypy
- GitHub Actions (CI)

## Requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker Desktop (PostgreSQL local)

## Puesta en marcha

```bash
# 1. Dependencias
uv sync

# 2. Configuracion local
Copy-Item .env.example .env

# 3. Base de datos (PostgreSQL expuesto en localhost:5433)
docker compose up -d

# 4. Migraciones y catalogos iniciales
uv run alembic upgrade head
uv run python -m app.db.seed

# 5. API en modo desarrollo
uv run uvicorn app.main:app --reload
```

- Health: <http://127.0.0.1:8000/health>
- OpenAPI/Swagger: <http://127.0.0.1:8000/docs>

> El contenedor expone PostgreSQL en el puerto `5433` para evitar conflictos con una
> instalacion local en `5432`. Ajusta `DATABASE_URL` en `.env` si usas otro puerto.

## API

Prefijo `/api/v1`:

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/games` | Lista paginada con filtros y orden |
| `POST` | `/games` | Crea un juego |
| `GET` | `/games/{id}` | Obtiene un juego |
| `PATCH` | `/games/{id}` | Actualiza parcialmente |
| `DELETE` | `/games/{id}?confirm=true` | Borra permanentemente |
| `GET` | `/catalogs` | Catálogos activos |
| `POST` | `/imports/excel` | Importa un `.xlsx` con upsert idempotente |

`DELETE` es permanente e irreversible: sin `confirm=true` responde 400 y no borra. La referencia
completa está en `/docs` (Swagger/OpenAPI).

### Importacion Excel

`POST /api/v1/imports/excel` recibe `multipart/form-data`:

- `file`: archivo `.xlsx` (máximo 10 MB).
- `sheet_name`: opcional; por defecto `Tabla_Videojuegos`.
- `dry_run`: opcional; valida y devuelve el reporte sin escribir en la base de datos.

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/imports/excel `
  -F "file=@data/Control de Videojuegos.xlsx" `
  -F "dry_run=true"
```

La importación es idempotente por `(título, plataforma, tienda)`: vuelve a importar el mismo
archivo actualiza los juegos existentes en lugar de duplicarlos. Si hay errores de fila no aplica
ningún cambio y devuelve el detalle en `errors` con `applied=false`; las incidencias no bloqueantes
se informan en `warnings`.

## Calidad

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest
```

## Documentacion del proyecto

- `docs/architecture.md`: cómo funciona la app, modelo de dominio, capas y errores.
- `AGENTS.md`: reglas de arquitectura, convenciones y flujo de trabajo.
- `PROJECT_PLAN.md`: fases, criterios de aceptacion y checklist de estado.

## Estructura

```text
app/
  api/v1/         Rutas HTTP, validacion de entrada, dependencias, status codes
  services/       Casos de uso y reglas de negocio
  repositories/   Acceso a datos y consultas SQLAlchemy
  integrations/   Clientes HTTP externos (RAWG, IGDB, ...)
  models/         Modelos SQLAlchemy
  schemas/        Esquemas Pydantic
  core/           Configuracion, base de datos, utilidades transversales
tests/
docs/             Documentacion de arquitectura y funcionamiento
```
