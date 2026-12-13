#!/usr/bin/env bash
# Compatibility entry point for paco_cli.py.
exec bash "$(dirname "$0")/../persona/run-python.sh" name -- "$@"
