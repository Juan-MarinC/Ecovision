# Proxy con la PWA ciudadana y el panel (admin-web) ya compilados. Contexto de build: raíz del repositorio.
FROM node:24-alpine AS build
WORKDIR /app
COPY frontend/citizen-web/package.json frontend/citizen-web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/citizen-web/ ./
RUN npx vite build

FROM node:24-alpine AS build-admin
WORKDIR /app
COPY frontend/admin-web/package.json frontend/admin-web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/admin-web/ ./
RUN npx vite build

FROM caddy:2.11-alpine
COPY infra/proxy/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
COPY --from=build-admin /app/dist /srv/admin
