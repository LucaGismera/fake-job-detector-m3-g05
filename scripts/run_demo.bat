@echo off
setlocal
REM Starts the G05 detector on http://localhost:PORT (default 8000).
REM Usage: run_demo.bat [port]
REM If the image is not on this computer, it is loaded from g05-fake-job-detector.tar.gz
REM (next to this script, or in ..\docker-image).
set "PORT=%~1"
if "%PORT%"=="" set "PORT=8000"
set "IMAGE=g05-fake-job-detector:latest"
cd /d "%~dp0"

docker info >nul 2>&1
if errorlevel 1 goto no_docker

docker image inspect %IMAGE% >nul 2>&1
if not errorlevel 1 goto start

set "TAR="
if exist "%~dp0g05-fake-job-detector.tar" set "TAR=%~dp0g05-fake-job-detector.tar"
if exist "%~dp0g05-fake-job-detector.tar.gz" set "TAR=%~dp0g05-fake-job-detector.tar.gz"
if exist "%~dp0..\docker-image\g05-fake-job-detector.tar.gz" set "TAR=%~dp0..\docker-image\g05-fake-job-detector.tar.gz"
if "%TAR%"=="" goto no_image
echo Loading the image from %TAR% (about 1-2 minutes)...
docker load -i "%TAR%"
if errorlevel 1 goto load_failed

:start
docker rm -f g05-fake-job-detector >nul 2>&1
docker run -d --name g05-fake-job-detector -p %PORT%:8000 %IMAGE% >nul
if errorlevel 1 goto run_failed

echo Waiting for the model to load...
set /a TRIES=0
:wait
ping -n 3 127.0.0.1 >nul
set /a TRIES+=1
curl -s http://localhost:%PORT%/api/health | findstr /r /c:"status.:.ok" >nul
if not errorlevel 1 goto ready
if %TRIES% GEQ 60 goto not_ready
goto wait

:ready
echo Running on http://localhost:%PORT%   (stop it with stop_demo.bat)
start "" http://localhost:%PORT%
endlocal
exit /b 0

:no_docker
echo ERROR: Docker is not running. Open Docker Desktop, wait until it says "Engine running" and try again.
pause
exit /b 1

:no_image
echo ERROR: the image is not on this computer and g05-fake-job-detector.tar.gz was not found next to this script.
echo Put the .tar.gz file in the docker-image folder of the project, or next to this script.
pause
exit /b 1

:load_failed
echo ERROR: docker load failed. Check that the .tar.gz file downloaded completely.
pause
exit /b 1

:run_failed
echo ERROR: the container could not start. If port %PORT% is busy, run: run_demo.bat 8080
pause
exit /b 1

:not_ready
echo ERROR: the model did not load in 2 minutes. Last log lines:
docker logs --tail 20 g05-fake-job-detector
pause
exit /b 1
