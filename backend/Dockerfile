# Imagen única del backend: API, worker y migraciones (ARCHITECTURE §1), con distinto comando.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install .

COPY alembic.ini ./
COPY migrations ./migrations

# Sin privilegios de root en ejecución.
RUN useradd --system --uid 10001 ecovision
USER ecovision

EXPOSE 8000
CMD ["uvicorn", "ecovision.bootstrap.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
