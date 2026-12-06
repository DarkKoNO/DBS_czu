#!/bin/sh
# Start SQL Trainer as an unprivileged user (PUID:PGID, default 1000:1000).
# Running as root only long enough to make the data volume writable for that user
# (a bind mount on a NAS is often owned by root or another user) and to give the user a name:
# the bundled PostgreSQL (initdb, postgres) looks up the current user and refuses to run as root.
set -e

if [ "$(id -u)" = "0" ]; then
    PUID="${PUID:-1000}"
    PGID="${PGID:-1000}"
    if ! getent group "$PGID" >/dev/null; then
        groupadd -g "$PGID" sqltrainer
    fi
    if ! getent passwd "$PUID" >/dev/null; then
        useradd -u "$PUID" -g "$PGID" -M -d /app/data -s /usr/sbin/nologin sqltrainer
    fi
    mkdir -p /app/data
    chown -R "$PUID:$PGID" /app/data
    exec setpriv --reuid="$PUID" --regid="$PGID" --clear-groups -- "$@"
fi
exec "$@"
