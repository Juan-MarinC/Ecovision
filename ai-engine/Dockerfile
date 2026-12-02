# Motor de IA (ADR-0003): sin estado, sin base de datos y sin puertos publicados.
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install .

# Sin privilegios de root en ejecución.
RUN useradd --system --uid 10001 ecovision
USER ecovision

EXPOSE 8080
CMD ["uvicorn", "ecovision_ai.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
