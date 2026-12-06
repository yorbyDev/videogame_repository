# PROJECT_PLAN.md

Plan de desarrollo por fases del backend. Actualizar el estado al inicio y cierre de cada fase.

## Leyenda y estado

```
Leyenda:  [ ] pendiente   [~] en progreso   [x] terminada
Fase actual: 3 - Import Excel (pendiente de aprobacion)
```

| Fase | Estado |
|---|---|
| 0. Bootstrap | `[x]` |
| 1. Dominio + BD | `[x]` |
| 2. CRUD Games | `[x]` |
| 3. Import Excel | `[ ]` |
| 4. Enriquecimiento (RAWG) | `[ ]` |
| 5. Analitica | `[ ]` |
| 6. Hardening | `[ ]` |

---

## Fase 0 - Bootstrap  `[x]`

- [x] Estructura de carpetas `app/` y `tests/`
- [x] `pyproject.toml` (uv, ruff, mypy, pytest)
- [x] `.gitignore` y `.env.example`
- [x] `app/core/config.py` con `Settings` (pydantic-settings)
- [x] `docker-compose.yml` con PostgreSQL 16
- [x] `app/main.py` con `/health`
- [x] `AGENTS.md` con reglas y flujo de trabajo
- [x] `PROJECT_PLAN.md` (este documento)
- [x] CI en `.github/workflows/ci.yml`
- [x] `git init` + remote `origin` (GitHub)
- [x] Primer commit y push a `main`
- [x] Verificar `docker compose up` (PostgreSQL 16.16 healthy)
- [x] Verificar CI en verde en GitHub (runs #1 y #2: success)

Aceptacion: `docker compose up` levanta Postgres y CI en verde.

## Fase 1 - Dominio + BD  `[x]`

- [x] Enums controlados (`InterestStatus`, `ExternalSource`)
- [x] Lookup tables `platforms`, `genres`, `store_formats`, `nuances` (extensibles)
- [x] Modelos `games` y `game_external_metadata` + indices y constraints
- [x] `core/database.py` (engine, `async_sessionmaker`, `get_session`)
- [x] Seed idempotente de catalogos (`python -m app.db.seed`)
- [x] Alembic configurado + migracion inicial aplicada/revertida
- [x] Repositorio base (`BaseRepository`, `CatalogRepository`) + tests de persistencia

Aceptacion: migracion up/down OK y tests de modelos pasan (20 tests).

Nota: plataforma, genero, tienda y matiz se modelan como tablas de catalogo (no Enum) para
permitir altas sin migracion; `InterestStatus` y `ExternalSource` permanecen como Enum.

## Fase 2 - CRUD Games  `[x]`

- [x] Schemas Pydantic (create/update/read/page/filtros)
- [x] `game_repository` con filtros, paginacion y orden
- [x] `game_service` con reglas de negocio
- [x] Endpoints `/api/v1/games` (POST, GET, GET/{id}, PATCH, DELETE)
- [x] `GET /api/v1/catalogs` de solo lectura
- [x] Indices verificados (`interest_status`, `is_installed`, `platform_id`, `nuance_id`)
- [x] Tests de integracion CRUD/filtros
- [x] Documentacion en `docs/architecture.md`

Aceptacion: filtros y paginacion probados; tests verdes (60 tests).

Nota: el borrado es fisico e irreversible y exige `confirm=true`; sin confirmacion responde 400.

## Fase 3 - Import Excel  `[ ]`

Requiere el `.xlsx` o al menos sus columnas y valores reales (sobre todo `matiz`).

- [ ] Definir mapeo de columnas y valores de Enums reales
- [ ] `import_service` idempotente (upsert por clave natural)
- [ ] Endpoint `POST /api/v1/imports/excel` + reporte
- [ ] Tests: subir dos veces el mismo archivo no duplica

Aceptacion: import idempotente y reporte de errores correcto.

## Fase 4 - Enriquecimiento (RAWG)  `[ ]`

- [ ] Interfaz `MetadataProvider` (Protocol) en `integrations/base.py`
- [ ] `rawg_client` con timeouts, reintentos y manejo de errores
- [ ] Cache de respuestas
- [ ] `enrichment_service` con trazabilidad (`source`, `external_id`, `verified_at`)
- [ ] Endpoints `POST /games/{id}/enrich` y `/enrichment/batch`
- [ ] Tests con HTTP mockeado; no pisa datos personales

Aceptacion: enriquecimiento no sobrescribe datos del usuario.

## Fase 5 - Analitica  `[ ]`

- [ ] `analytics_repository` con agregados SQL
- [ ] Endpoints `/analytics/backlog`, `/storage`, `/hours`, `/cross-tab`
- [ ] Tests de agregados con dataset controlado

Aceptacion: cifras de GB, horas y cruces correctas.

## Fase 6 - Hardening  `[ ]`

- [ ] Cobertura de tests objetivo
- [ ] `mypy` estricto y `ruff` sin warnings
- [ ] Docs OpenAPI revisadas
- [ ] Revision de indices/rendimiento
- [ ] CI completo en verde

Aceptacion: pipeline completo pasa.
