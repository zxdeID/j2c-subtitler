@echo off
setlocal
cd /d "%~dp0\.."

where node >nul 2>nul
if errorlevel 1 (
  echo 未检测到 Node.js，请先安装 Node.js。
  pause
  exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
  echo 未检测到 Python，请先安装 Python 3。
  pause
  exit /b 1
)

if not exist node_modules (
  call npm.cmd install
  if errorlevel 1 (
    echo 依赖安装失败。
    pause
    exit /b 1
  )
)

if not exist frontend\node_modules (
  call npm.cmd --prefix frontend install
  if errorlevel 1 (
    echo 前端依赖安装失败。
    pause
    exit /b 1
  )
)

call npm.cmd run start
if errorlevel 1 (
  echo 启动失败。
  pause
  exit /b 1
)
