# EcoVision Medellín

Plataforma de inteligencia ambiental urbana y participación ciudadana para identificar, verificar y monitorear puntos críticos de residuos. Piloto: barrio Tejelo, comuna 5 (Castilla), Medellín.

- Documentación de arquitectura y decisiones: [`docs/`](docs/) (empieza por `ARCHITECTURE.md` y `ROADMAP.md`).
- Licencia: código [Apache-2.0](LICENSE); documentación [CC BY 4.0](docs/LICENSE).

## Desarrollo local (etapa 0: datos sintéticos)

Requisitos: Docker y Python 3.14.

```bash
cp .env.example .env        # cambia todas las contraseñas
docker compose up -d        # PostgreSQL 18 + PostGIS 3.7 (puerto 55432) y SeaweedFS S3 (puerto 8333)
cd backend
python -m venv .venv && .venv/Scripts/pip install -e ".[dev]"   # en Linux/macOS: .venv/bin/
.venv/Scripts/alembic upgrade head
.venv/Scripts/pytest -q
.venv/Scripts/uvicorn ecovision.bootstrap.api:create_app --factory --reload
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

Buckets (fotos privadas y teselas públicas), mapa base y worker del outbox:

```bash
.venv/Scripts/python -m ecovision.bootstrap.cli init-storage
# Recorte OSM con go-pmtiles (https://github.com/protomaps/go-pmtiles); Medellín ≈ 10 MB:
#   pmtiles extract https://build.protomaps.com/AAAAMMDD.pmtiles medellin.pmtiles --bbox=-75.7193,6.1629,-75.4719,6.3749
.venv/Scripts/python -m ecovision.bootstrap.cli upload-basemap medellin.pmtiles
.venv/Scripts/python -m ecovision.bootstrap.worker
```

El mapa base usa datos © OpenStreetMap contributors (ODbL): la atribución debe verse en el mapa.

La base de datos usa el puerto 55432 para no chocar con un PostgreSQL local; se puede cambiar con `DB_HOST_PORT`. En Windows, usa `127.0.0.1` en las URL en lugar de `localhost`: así se evita una espera de unos 10 s por IPv6.

Comprobaciones de calidad (también las ejecuta CI): `ruff check .`, `ruff format --check .`, `mypy`, `lint-imports`, `pip-audit --skip-editable`.
