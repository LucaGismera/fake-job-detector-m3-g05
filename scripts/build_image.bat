@echo off
REM Builds the Docker image (needs Docker Desktop running and the model in model\)
cd /d "%~dp0.."
if not exist model\config.json (
  echo ERROR: model\ is empty. Copy the fine-tuned model there first ^(see README^).
  exit /b 1
)
docker build -t g05-fake-job-detector:latest .
