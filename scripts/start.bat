@echo off
setlocal
cd /d "%~dp0\.."

where node >nul 2>nul
if errorlevel 1 (
  echo Node.js was not found. Please install Node.js first.
  pause
  exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Please install Python 3 first.
  pause
  exit /b 1
)

if not exist node_modules (
  call npm.cmd install
  if errorlevel 1 (
    echo Dependency installation failed.
    pause
    exit /b 1
  )
)

if not exist frontend\node_modules (
  call npm.cmd --prefix frontend install
  if errorlevel 1 (
    echo Frontend dependency installation failed.
    pause
    exit /b 1
  )
)

call npm.cmd run start
if errorlevel 1 (
  echo Startup failed.
  pause
  exit /b 1
)
