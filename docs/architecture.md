# Arquitectura

Documento de referencia para entender cómo está organizada la aplicación, qué modela y cómo
fluye una petición. Para instalación y comandos, ver `README.md`. Para reglas de trabajo, ver
`AGENTS.md`. Para el estado de las fases, ver `PROJECT_PLAN.md`.

## Propósito

Backend personal para gestionar, enriquecer y analizar un catálogo de videojuegos. Expone una API
HTTP para el CRUD del catálogo, importación desde Excel, enriquecimiento con APIs externas y
analítica de backlog/almacenamiento/horas.

## Stack

- Python 3.12 + uv
- FastAPI async + Uvicorn
- SQLAlchemy 2.x async + asyncpg + PostgreSQL 16
- Alembic para migraciones
- Pydantic v2 + pydantic-settings
- httpx y openpyxl para integraciones/importación
- pytest + pytest-asyncio, ruff, mypy
- GitHub Actions

## Capas y dependencias

```text
app/api/v1/          Rutas HTTP, validación de entrada, status codes
        |
        v
app/services/        Casos de uso, reglas de negocio, transacciones
        |
        +----------------------+
        v                      v
app/repositories/            app/integrations/
Acceso a BD (SQLAlchemy)     Clientes HTTP externos
        |
        v
app/models/          Modelos SQLAlchemy
```

Regla: `api -> services -> repositories / integrations`. Nunca al revés.

- `app/api/`: no contiene SQLAlchemy ni clientes HTTP. Traduce errores de dominio a HTTP.
- `app/services/`: orquesta casos de uso, valida reglas y confirma transacciones.
- `app/repositories/`: consultas y persistencia. No conoce HTTP ni reglas de negocio.
- `app/integrations/`: clientes externos aislados con timeouts y manejo de errores.
- `app/models/`: modelos relacionales. No importa esquemas Pydantic.
- `app/schemas/`: contratos Pydantic de entrada/salida. No importa modelos SQLAlchemy.
- `app/core/`: configuración, sesión de BD y utilidades transversales.

## Modelo de dominio

### `games`

Representa un videojuego en una plataforma y tienda/formato concretos.

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID | PK |
| `title` | string(255) | Título tal como lo registra el usuario |
| `platform_id` | int | FK a `platforms` |
| `genre_id` | int | FK a `genres` |
| `store_format_id` | int | FK a `store_formats` |
| `nuance_id` | int | FK a `nuances` |
| `interest_status` | enum | Estado de interés |
| `is_installed` | bool | Instalado actualmente |
| `size_gb` | numeric(8,2) | Tamaño en GB |
| `created_at` / `updated_at` | timestamptz | Auditoría básica |

Invariantes:

- Único por `(title, platform_id, store_format_id)`.
- `size_gb >= 0`.
- FKs con `ON DELETE RESTRICT` para no borrar catálogos en uso.
- `interest_status` por defecto: `Pendiente`.
- `is_installed` por defecto: `false`.
- `size_gb` por defecto: `0`.

### `game_external_metadata`

Datos enriquecidos desde fuentes externas, separados de los datos personales del usuario.

| Campo | Tipo | Notas |
|---|---|---|
| `id` | UUID | PK |
| `game_id` | UUID | FK a `games`, `ON DELETE CASCADE` |
| `source` | enum | `rawg`, `igdb`, `manual` |
| `external_id` | string(64) | ID en la fuente |
| `full_title` | string(512) | Título oficial |
| `publisher` | string(255) | Editor |
| `average_rating` | numeric(4,2) | Rating externo |
| `estimated_hours` | numeric(6,1) | Horas estimadas |
| `genres` | JSON | Géneros de la fuente |
| `raw_payload` | JSON | Respuesta original |
| `verified_at` | timestamptz | Última verificación |

Restricciones: único por `(game_id, source)` y por `(source, external_id)`.

### Catálogos

`platforms`, `genres`, `store_formats` y `nuances` comparten estructura:

- `id`, `name`, `slug` único, `sort_order`, `is_active`.
- Se modelan como tablas (no Enum) para permitir altas sin migración.
- `slug` se genera normalizando el nombre (minúsculas, sin acentos, separado por guiones).

### Enums controlados

- `InterestStatus`: `Pendiente`, `No me interesa`, `Pausado`, `Completado`, `Abandonado`,
  `Jugando`, `Demo`.
- `ExternalSource`: `rawg`, `igdb`, `manual`.

Los enums se persisten como texto con `native_enum=False` y `values_callable`, por lo que la BD
guarda el valor legible (por ejemplo, `Pendiente`), no el nombre del miembro.

## Flujo de una petición

Ejemplo `POST /api/v1/games`:

1. FastAPI valida el body con `GameCreate`.
2. La dependencia construye `GameService` con una `AsyncSession`.
3. El service valida que los cuatro catálogos existan.
4. Comprueba duplicado por clave natural `(title, platform_id, store_format_id)`.
5. Crea el `Game`, hace `commit` y vuelve a consultarlo con relaciones cargadas.
6. El endpoint serializa `GameRead` (incluye `platform`, `genre`, `store_format`, `nuance`).

Las relaciones se cargan con `selectinload` para evitar lazy loading en contexto async. Tras un
`commit`, el service vuelve a leer la entidad para devolver timestamps y relaciones actualizadas.

## API

Prefijo: `/api/v1`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/games` | Lista paginada con filtros y orden |
| `POST` | `/games` | Crea un juego |
| `GET` | `/games/{id}` | Obtiene un juego |
| `PATCH` | `/games/{id}` | Actualiza parcialmente |
| `DELETE` | `/games/{id}?confirm=true` | Borra permanentemente |
| `GET` | `/catalogs` | Catálogos activos |
| `POST` | `/imports/excel` | Importa un `.xlsx` (upsert idempotente) |
| `GET` | `/health` | Estado del servicio (raíz) |

Filtros de `GET /games`: `q`, `platform_id`, `genre_id`, `store_format_id`, `nuance_id`,
`interest_status`, `is_installed`, `min_size_gb`, `max_size_gb`, `page`, `page_size`, `sort_by`,
`sort_order`.

La referencia completa y ejemplos interactivos están en `/docs` (OpenAPI/Swagger).

## Importación Excel

`POST /api/v1/imports/excel` importa el catálogo desde un `.xlsx` usando `multipart/form-data`.
Acepta `sheet_name` (por defecto `Tabla_Videojuegos`) y `dry_run` (previsualiza sin escribir).

Flujo:

1. `app/services/excel_parser.py` lee el archivo en memoria con `openpyxl`, valida tamaño
   (máximo 10 MB), hoja y cabeceras, y devuelve filas crudas.
2. `ImportService` valida todas las filas antes de escribir: título, catálogos, estado,
   instalación y tamaño.
3. Resuelve plataforma, género, tienda y matiz por nombre; crea los que falten con
   `CatalogRepository.get_or_create`.
4. Hace upsert por clave natural `(title, platform_id, store_format_id)`: actualiza los campos
   del juego si ya existe o lo crea si no.
5. Si hay errores de fila no aplica ningún cambio (todo o nada). `dry_run` valida y devuelve
   conteos proyectados sin persistir.

Mapeo relevante:

- `Instalación`: `Instalado` → `true`, `No instalado` → `false`.
- `Espacio (GB)`: admite coma o punto decimal y rechaza negativos.
- `Estado de Juego`: debe coincidir con `InterestStatus`.
- `Arcade / Casual` en `Matiz de Juego` se importa como `No aplica` y genera un warning.
- Las erratas de los títulos se conservan tal como están en el Excel.
- Filas duplicadas por clave natural dentro del archivo se reportan como error.

El reporte incluye `sheet`, `dry_run`, `applied`, `rows_read`, `created`, `updated`, `skipped`,
`catalogs_created`, `errors` y `warnings`. Los errores de fila devuelven HTTP 200 con
`applied=false`; un workbook inválido (formato, hoja o cabeceras) responde 422.

## Modelo de errores

| Código | Cuándo |
|---|---|
| 400 | `DELETE` sin `confirm=true` |
| 404 | Juego no encontrado |
| 409 | Duplicado por clave natural o restricción de unicidad |
| 422 | Validación Pydantic, referencia inexistente o workbook inválido |

La importación con errores de fila responde 200 con el reporte y `applied=false`; no aplica
cambios. Los errores de dominio se definen en `app/services/errors.py` y se traducen a HTTP en
`app/api/errors.py`. Los servicios no importan FastAPI.

## Borrado

El borrado es físico y permanente. La API exige `confirm=true`; sin ese parámetro responde 400 y
no elimina nada. Al borrar un juego, su `game_external_metadata` se elimina por cascada. No hay
papelera ni restauración: la información no se puede recuperar.

La UI deberá mostrar una advertencia explícita antes de enviar la confirmación. El flag del
backend evita borrados accidentales desde scripts o clientes, pero no sustituye a la autorización
(que se añadirá cuando exista autenticación).

## Configuración y datos

- Variables en `.env` (ver `.env.example`). `DATABASE_URL` usa `localhost:5433` en local para no
  chocar con PostgreSQL en `5432`; en CI se usa `5432`.
- Migraciones: `uv run alembic upgrade head` / `uv run alembic downgrade base`.
- Catálogos iniciales: `uv run python -m app.db.seed` (idempotente).
- Tests: `uv run pytest`; usan `TEST_DATABASE_URL` y recrean el esquema por test.

## Referencias

- `README.md`: puesta en marcha y comandos.
- `AGENTS.md`: reglas de arquitectura y flujo de trabajo.
- `PROJECT_PLAN.md`: fases, criterios de aceptación y estado.
- `/docs`: OpenAPI generado por FastAPI.
