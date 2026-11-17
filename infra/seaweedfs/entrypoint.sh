#!/bin/sh
# Genera la configuración de identidades S3 desde variables de entorno (sin secretos en el repo)
# y arranca SeaweedFS con master, volume, filer y gateway S3 en un solo proceso (ADR-0006).
set -eu
: "${S3_ACCESS_KEY:?S3_ACCESS_KEY es obligatorio}"
: "${S3_SECRET_KEY:?S3_SECRET_KEY es obligatorio}"

cat > /tmp/s3.json <<EOF
{"identities": [{"name": "ecovision",
  "credentials": [{"accessKey": "${S3_ACCESS_KEY}", "secretKey": "${S3_SECRET_KEY}"}],
  "actions": ["Admin", "Read", "List", "Tagging", "Write"]}]}
EOF

exec weed server -dir=/data -s3 -s3.port=8333 -s3.config=/tmp/s3.json -master.volumeSizeLimitMB=1024
