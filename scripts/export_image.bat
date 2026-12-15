@echo off
REM Saves the image to ONE compressed file (docker-image\g05-fake-job-detector.tar.gz, about 0.9 GB)
REM that the other groups load with run_demo.bat. "docker load" opens it directly.
cd /d "%~dp0.."
if not exist docker-image mkdir docker-image
echo Saving the image (a few minutes)...
docker save -o docker-image\g05-fake-job-detector.tar g05-fake-job-detector:latest || exit /b 1
echo Compressing...
docker run --rm -v "%cd%\docker-image:/d" python:3.12-slim gzip -f /d/g05-fake-job-detector.tar || exit /b 1
dir docker-image
echo Saved docker-image\g05-fake-job-detector.tar.gz
