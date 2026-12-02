# EcoVision Medellín

En muchas esquinas de Medellín pasa lo mismo: la basura se acumula, alguien la recoge y a las dos semanas está ahí otra vez. Los vecinos saben muy bien dónde ocurre, pero ese dato rara vez llega a quien puede hacer algo, y cuando llega se pierde en un grupo de WhatsApp o en una llamada que nadie anota.

EcoVision es un intento de cerrar ese hueco. Quien ve el problema toma una foto, marca el sitio en el mapa y envía el reporte, sin crear cuenta. Le queda un código para consultar en qué va. Otros vecinos pueden confirmar que la basura sigue ahí, el equipo revisa cada reporte y, cuando varios señalan el mismo sitio, se juntan en un solo lugar con su propia historia: cuándo se reportó, cuándo se limpió y si volvió a aparecer.

Empieza en pequeño, con un piloto en el barrio Tejelo (comuna 5, Castilla).

## Qué hay hecho

- **Portal ciudadano** (`frontend/citizen-web`). Una web que se puede instalar en el celular para reportar, ver el mapa del barrio y consultar un reporte con su código. No pide cuenta y está pensada para leerse bien con lector de pantalla y con letra grande.
- **Panel del equipo** (`frontend/admin-web`). Para revisar reportes, desenfocar caras o placas antes de que una foto se publique, seguir cada lugar y sus limpiezas, y dar de alta al personal.
- **API** (`backend/`). FastAPI sobre PostgreSQL con PostGIS. Está organizada por módulos (reportes, validación, monitoreo, intervenciones, analítica…) y unas reglas automáticas impiden que un módulo use por dentro las piezas de otro.
- **Motor de IA** (`ai-engine/`). Un servicio aparte que revisa cada foto que llega y le deja al equipo una sugerencia: si se ve borrosa, oscura o muy pequeña. Nunca decide nada ni se muestra al ciudadano. El detector de basura todavía no está; ver la fase F5 en [`docs/TASKS.md`](docs/TASKS.md).

## Sobre la privacidad

A quien reporta no se le pide nombre ni correo. Las fotos se recodifican sin sus metadatos, incluida la ubicación GPS del teléfono, y el original queda en un almacenamiento privado. Lo que se publica es una copia reducida que alguien del equipo revisó antes, y en el mapa público la ubicación es aproximada. El detalle está en [`docs/PRIVACY_COMPLIANCE.md`](docs/PRIVACY_COMPLIANCE.md).

## En qué punto está

Todavía no está en producción: todo corre en local y con datos de prueba. Lo que falta (pruebas con vecinos de verdad, un entorno de staging y la parte de inteligencia artificial) está en [`docs/ROADMAP.md`](docs/ROADMAP.md) y [`docs/TASKS.md`](docs/TASKS.md).

Si quieres entender cómo está armado, empieza por [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md). Las decisiones importantes, con sus razones, están en [`docs/adr/`](docs/adr/).

El código va bajo [Apache-2.0](LICENSE) y la documentación bajo [CC BY 4.0](docs/LICENSE).

## Cómo levantarlo en local

Requisitos: Docker y Python 3.14.

```bash
cp .env.example .env        # cambia todas las contraseñas
docker compose up -d --build   # BD, S3, migraciones + buckets, API, worker y proxy
# Portal ciudadano (build de producción tras el proxy): http://127.0.0.1:58080
curl http://127.0.0.1:58080/api/v1/categories
cd backend
python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"   # en Linux/macOS: .venv/bin/
.venv/Scripts/alembic upgrade head
.venv/Scripts/pytest -q
.venv/Scripts/uvicorn ecovision.bootstrap.api:create_app --factory --reload --port 58001
```

Límites territoriales oficiales de Medellín (Alcaldía; licencia por confirmar, solo uso local):

```bash
.venv/Scripts/python -m ecovision.bootstrap.cli import-medellin-territories
.venv/Scripts/python -m ecovision.bootstrap.cli set-reporting NEIGHBORHOOD 0504 --enable   # activar Tejelo
```

Primer administrador (la contraseña se pide por teclado; nunca va como argumento):

```bash
.venv/Scripts/python -m ecovision.bootstrap.cli create-admin --email tu-correo@ejemplo.org
```

El resto del personal (moderadores, analistas y otros administradores) se crea desde el panel, en «Personal»: el servidor genera una contraseña temporal que la persona cambia al entrar.

Buckets (fotos privadas y teselas públicas), mapa base y worker del outbox:

```bash
.venv/Scripts/python -m ecovision.bootstrap.cli init-storage
# Recorte OSM con go-pmtiles (https://github.com/protomaps/go-pmtiles); Medellín ≈ 10 MB:
#   pmtiles extract https://build.protomaps.com/AAAAMMDD.pmtiles medellin.pmtiles --bbox=-75.7193,6.1629,-75.4719,6.3749
.venv/Scripts/python -m ecovision.bootstrap.cli upload-basemap medellin.pmtiles
.venv/Scripts/python -m ecovision.bootstrap.worker
```

El mapa base usa datos © OpenStreetMap contributors (ODbL): la atribución debe verse en el mapa.

Puertos locales, elegidos para no chocar con otros servicios y configurables: base de datos 55432 (`DB_HOST_PORT`), S3 8333 (`S3_HOST_PORT`) API 58000 (`API_HOST_PORT`) y proxy 58080 (`PROXY_HOST_PORT`). Para desarrollar con recarga en caliente, ejecuta uvicorn desde el venv en lugar del contenedor `api`. En Windows, usa `127.0.0.1` en las URL en lugar de `localhost`: así se evita una espera de unos 10 s por IPv6.

Portal ciudadano (PWA), con la API y el almacenamiento levantados:

```bash
cd frontend/citizen-web
npm install
npm run dev      # http://127.0.0.1:5173 (redirige /api y /tiles al backend local)
npm test         # Vitest
npm run e2e      # Playwright + axe con el Edge del sistema (PW_CHANNEL=chromium para otro)
```

Comprobaciones de calidad (también las ejecuta CI): `ruff check .`, `ruff format --check .`, `mypy`, `lint-imports`, `pip-audit --skip-editable`.
