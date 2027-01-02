#!/bin/sh

set -e

flask db upgrade

exec gunicorn "tiny_bank_v2:create_app('production')" --bind "0.0.0.0:${PORT:-5000}"
