#!/bin/sh
# Start SQL Trainer as an unprivileged user (PUID:PGID, default 1000:1000).
# Running as root only long enough to make the data volume writable for that user
# (a bind mount on a NAS is often owned by root or another user).
set -e

if [ "$(id -u)" = "0" ]; then
    PUID="${PUID:-1000}"
    PGID="${PGID:-1000}"
    mkdir -p /app/data
    chown -R "$PUID:$PGID" /app/data
    exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups -- "$@"
fi
exec "$@"
