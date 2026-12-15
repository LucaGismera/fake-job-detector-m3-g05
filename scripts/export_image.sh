#!/usr/bin/env sh
# Saves the image to ONE compressed file (docker-image/g05-fake-job-detector.tar.gz, about 0.9 GB)
set -e
cd "$(dirname "$0")/.."
mkdir -p docker-image
docker save g05-fake-job-detector:latest | gzip > docker-image/g05-fake-job-detector.tar.gz
ls -lh docker-image
