#!/usr/bin/env sh
# Starts the G05 detector on http://localhost:PORT (default 8000). Usage: sh run_demo.sh [port]
PORT="${1:-8000}"
IMAGE=g05-fake-job-detector:latest
cd "$(dirname "$0")"

docker info >/dev/null 2>&1 || { echo "ERROR: Docker is not running. Open Docker Desktop and try again."; exit 1; }

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  TAR=""
  for f in ./g05-fake-job-detector.tar.gz ./g05-fake-job-detector.tar ../docker-image/g05-fake-job-detector.tar.gz; do [ -f "$f" ] && TAR="$f" && break; done
  [ -n "$TAR" ] || { echo "ERROR: image not found and no g05-fake-job-detector.tar.gz next to this script."; exit 1; }
  echo "Loading the image from $TAR (about 1 minute)..."
  docker load -i "$TAR"
fi

docker rm -f g05-fake-job-detector >/dev/null 2>&1
docker run -d --name g05-fake-job-detector -p "$PORT":8000 "$IMAGE" >/dev/null \
  || { echo "ERROR: the container could not start. If port $PORT is busy: sh run_demo.sh 8080"; exit 1; }

echo "Waiting for the model to load..."
i=0
until curl -s "http://localhost:$PORT/api/health" | grep -q '"status":"ok"'; do
  i=$((i+1)); sleep 2
  if [ $i -ge 60 ]; then echo "ERROR: the model did not load in 2 minutes:"; docker logs --tail 20 g05-fake-job-detector; exit 1; fi
done
echo "Running on http://localhost:$PORT  (stop it with: sh stop_demo.sh)"
(open "http://localhost:$PORT" 2>/dev/null || xdg-open "http://localhost:$PORT" 2>/dev/null) &
