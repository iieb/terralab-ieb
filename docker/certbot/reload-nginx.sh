#!/bin/sh
set -eu

project_name="${COMPOSE_PROJECT_NAME:-terralab-ieb}"
nginx_container_id="$(docker ps \
  --filter "label=com.docker.compose.project=${project_name}" \
  --filter "label=com.docker.compose.service=nginx" \
  -q | head -n1)"

if [ -n "$nginx_container_id" ]; then
  docker kill -s HUP "$nginx_container_id"
fi