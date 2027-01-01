#!/bin/sh
# One process with a few threads: worlds live in its memory, and the save file decides what is true.
set -eu
exec gunicorn "product.api.server:create()" --bind "0.0.0.0:${PORT:-8080}" --workers 1 --threads 4 --timeout 60 --graceful-timeout 20 --worker-tmp /dev/shm --access-logfile - --access-logformat '%(t)s %(m)s %(U)s %(s)s %(M)sms'
