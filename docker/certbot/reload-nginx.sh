#!/bin/sh
set -eu

# When this container joins nginx's PID namespace, nginx's master process is PID 1.
kill -HUP 1