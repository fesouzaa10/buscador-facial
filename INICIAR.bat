@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ==========================================
echo   BUSCA DE FOTOS POR ROSTO - VERSAO REVISADA
echo   YuNet + SFace
 echo ==========================================
echo.

REM Este projeto fixa Python 3.12 para evitar incompatibilidades
REM de bibliotecas binarias com versoes mais novas do Python.
where py >nul 2>nul
if errorlevel 1 (
  echo ERRO: o Python Launcher ^(py^) nao foi encontrado.
  echo Instale Python 3.12 e marque a opcao Python Launcher.
  goto erro
)

py -3.12 --version >nul 2>nul
if errorlevel 1 (
  echo ERRO: Python 3.12 nao foi encontrado.
  echo Instale Python 3.12 e execute este arquivo novamente.
  goto erro
)

REM Recria o ambiente se ele estiver ausente ou usar outra versao.
if exist "backend\.venv\Scripts\python.exe" (
  backend\.venv\Scripts\python.exe -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,12) else 1)" >nul 2>nul
  if errorlevel 1 (
    echo Ambiente virtual com versao diferente detectado. Recriando...
    rmdir /s /q "backend\.venv"
  )
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo [1/5] Criando ambiente virtual com Python 3.12...
  py -3.12 -m venv backend\.venv
  if errorlevel 1 goto erro
)

set "PYTHON=%~dp0backend\.venv\Scripts\python.exe"

echo [2/5] Atualizando pip...
"%PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto erro

echo [3/5] Instalando dependencias Python...
"%PYTHON%" -m pip install -r backend\requirements.txt
if errorlevel 1 goto erro

echo [4/5] Baixando/verificando modelos YuNet e SFace...
"%PYTHON%" backend\baixar_modelos.py
if errorlevel 1 goto erro

if not exist "frontend\node_modules" (
  echo [5/5] Instalando dependencias do frontend...
  pushd frontend
  call npm ci
  if errorlevel 1 (
    popd
    goto erro
  )
  popd
) else (
  echo [5/5] Frontend ja instalado.
)

echo.
echo Iniciando backend...
start "Busca Fotos - Backend" cmd /k "cd /d ""%~dp0backend"" && ""%PYTHON%"" -m uvicorn main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

echo Iniciando frontend...
start "Busca Fotos - Frontend" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"

timeout /t 4 /nobreak >nul
start "" "http://127.0.0.1:5173"

echo.
echo Projeto iniciado.
exit /b 0

:erro
echo.
echo ERRO durante a instalacao/inicializacao. A mensagem acima indica a causa.
pause
exit /b 1
