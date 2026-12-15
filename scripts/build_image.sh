#!/usr/bin/env sh
set -e
cd "$(dirname "$0")/.."
[ -f model/config.json ] || { echo "ERROR: model/ is empty. Copy the fine-tuned model there first."; exit 1; }
docker build -t g05-fake-job-detector:latest .
