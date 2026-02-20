#!/bin/sh
chmod 600 /root/.ssh/id_migration 2>/dev/null || true
exec "$@"
