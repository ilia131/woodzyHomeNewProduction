#!/bin/sh
set -eu

cd "$(dirname "$0")/.."

if [ ! -f .env ]; then
    printf '%s\n' 'Create the production .env using .env.example before deployment.' >&2
    exit 1
fi

docker compose config --quiet
docker compose up --detach --build --wait
docker compose ps
