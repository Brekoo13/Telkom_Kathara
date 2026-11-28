@echo off
setlocal EnableDelayedExpansion

if "%~1"=="" (
    echo Usage: .\connect.bat ^<device_name^>
    echo Example: .\connect.bat r1
    exit /b 1
)

set "DEVICE=%~1"
set "COUNT=0"
set "CONTAINER_ID="
rem no "What's next" hints from Docker Desktop when the shell exits
set "DOCKER_CLI_HINTS=false"

docker info >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not running. Start Docker Desktop, wait until it has started, and try again.
    exit /b 1
)

rem Kathara labels every container with app=kathara and name=<device>,
rem so the filter matches the device name exactly (not as a substring).
for /f "tokens=1,2" %%A in ('docker ps -f "label=app=kathara" -f "label=name=%DEVICE%" --format "{{.ID}} {{.Names}}"') do (
    set /a COUNT+=1
    set "CONTAINER_ID=%%A"
    echo   - %%A ^(%%B^)
)

if %COUNT%==0 (
    echo [ERROR] No running Kathara device found with the name: %DEVICE%
    exit /b 1
)

if %COUNT%==1 (
    echo Connecting to %DEVICE%...
    docker exec -it !CONTAINER_ID! /bin/bash
    exit /b
)

echo [ERROR] %COUNT% running devices are called %DEVICE% ^(is another lab still running?^).
echo         Stop the other lab with "kathara lclean" in its folder, or use: kathara connect %DEVICE%
exit /b 1
