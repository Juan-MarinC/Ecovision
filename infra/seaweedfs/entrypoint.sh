#!/bin/sh
# Genera la configuración de identidades S3 desde variables de entorno (sin secretos en el repo)
# y arranca SeaweedFS con master, volume, filer y gateway S3 en un solo proceso (ADR-0006).
set -eu
: "${S3_ACCESS_KEY:?S3_ACCESS_KEY es obligatorio}"
: "${S3_SECRET_KEY:?S3_SECRET_KEY es obligatorio}"

# "anonymous" solo puede LEER las teselas del mapa base (ADR-0014) y las versiones públicas de
# fotos aprobadas (ADR-0011). Sin "List": las claves no se pueden enumerar. Los originales
# (media-private) siguen exigiendo credenciales.
cat > /tmp/s3.json <<EOF
{"identities": [
  {"name": "ecovision",
   "credentials": [{"accessKey": "${S3_ACCESS_KEY}", "secretKey": "${S3_SECRET_KEY}"}],
   "actions": ["Admin", "Read", "List", "Tagging", "Write"]},
  {"name": "anonymous", "actions": ["Read:tiles", "Read:media-public"]}
]}
EOF

# -volume.max: el valor por defecto (8) se agota con pocos buckets, porque cada bucket usa sus
# propios volúmenes. Los volúmenes no se preasignan: el límite no reserva disco.
exec weed server -dir=/data -s3 -s3.port=8333 -s3.config=/tmp/s3.json \
  -master.volumeSizeLimitMB=1024 -volume.max=64
