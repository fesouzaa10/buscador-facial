
@echo off
setlocal EnableExtensions
cd /d "%~dp0"

title Buscador Facial - Inicializador

echo ==========================================
echo           BUSCADOR FACIAL
echo              YuNet + SFace
echo ==========================================
echo.

REM Verifica o Python Launcher.
where py >nul 2>nul
if errorlevel 1 (
    echo ERRO: Python Launcher ^(py^) nao encontrado.
    echo Instale Python 3.12 e marque a opcao Python Launcher.
    goto erro
)

REM Verifica Python 3.12.
py -3.12 --version >nul 2>nul
if errorlevel 1 (
    echo ERRO: Python 3.12 nao foi encontrado.
    goto erro
)

REM Verifica a versao do ambiente virtual existente.
if exist "backend\.venv\Scripts\python.exe" (
    "backend\.venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,12) else 1)" >nul 2>nul
    if errorlevel 1 (
        echo Ambiente virtual com versao incorreta. Recriando...
        rmdir /s /q "backend\.venv"
        if exist "backend\.venv" goto erro
    )
)

REM Cria o ambiente virtual se necessario.
if not exist "backend\.venv\Scripts\python.exe" (
    echo [1/5] Criando ambiente virtual...
    py -3.12 -m venv backend\.venv
    if errorlevel 1 goto erro
) else (
    echo [1/5] Ambiente virtual encontrado.
)

set "PYTHON=%~dp0backend\.venv\Scripts\python.exe"

REM Atualiza pip.
echo.
echo [2/5] Atualizando pip...
"%PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto erro

REM Instala dependencias.
echo.
echo [3/5] Verificando dependencias Python...
"%PYTHON%" -m pip install -r backend\requirements.txt
if errorlevel 1 goto erro

REM Verifica modelos.
echo.
echo [4/5] Verificando modelos YuNet e SFace...
"%PYTHON%" backend\baixar_modelos.py
if errorlevel 1 goto erro

REM Verifica dependencias do frontend.
echo.
echo [5/5] Verificando frontend...

if not exist "frontend\node_modules" (
    echo Instalando dependencias do frontend...
    pushd frontend
    call npm ci
    if errorlevel 1 (
        popd
        goto erro
    )
    popd
) else (
    echo Dependencias do frontend encontradas.
)

echo.
echo ==========================================
echo        VERIFICANDO PORTAS
echo ==========================================
echo.

REM Verifica se a porta 8000 esta ocupada.
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }" >nul 2>nul

if errorlevel 1 (
    echo Backend nao encontrado. Iniciando...
    start "Buscador Facial - Backend" /D "%~dp0backend" "%PYTHON%" -m uvicorn main:app --host 127.0.0.1 --port 8000
) else (
    echo Porta 8000 ja esta ocupada. Nao sera iniciada outra instancia.
)

REM Verifica se a porta 5173 esta ocupada.
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }" >nul 2>nul

if errorlevel 1 (
    echo Frontend nao encontrado. Iniciando...
    start "Buscador Facial - Frontend" /D "%~dp0frontend" cmd /k "npm run dev -- --host 127.0.0.1 --port 5173 --strictPort"
) else (
    echo Porta 5173 ja esta ocupada. Nao sera iniciada outra instancia.
)

echo.
echo Aguardando verificacao dos servidores...

REM Aguarda e verifica o backend.
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 20;$i++){try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:8000/openapi.json' -TimeoutSec 2; if($r.StatusCode -eq 200){$ok=$true;break}}catch{}; Start-Sleep -Seconds 1}; if($ok){exit 0}else{exit 1}" >nul 2>nul

if errorlevel 1 (
    echo AVISO: Backend nao respondeu corretamente na porta 8000.
) else (
    echo Backend funcionando.
)

REM Aguarda e verifica o frontend.
powershell -NoProfile -Command "$ok=$false; for($i=0;$i -lt 20;$i++){try{$r=Invoke-WebRequest -Uri 'http://127.0.0.1:5173/' -TimeoutSec 2; if($r.StatusCode -eq 200){$ok=$true;break}}catch{}; Start-Sleep -Seconds 1}; if($ok){exit 0}else{exit 1}" >nul 2>nul

if errorlevel 1 (
    echo AVISO: Frontend nao respondeu corretamente na porta 5173.
) else (
    echo Frontend funcionando.
)

echo.
echo ==========================================
echo       VERIFICACAO CONCLUIDA
echo ==========================================
echo.

start "" "http://127.0.0.1:5173"

echo Se algum servidor apresentar erro, confira o respectivo terminal.
echo.
pause
exit /b 0

:erro
echo.
echo ==========================================
echo ERRO NA INSTALACAO OU INICIALIZACAO.
echo Confira a mensagem exibida acima.
echo ==========================================
echo.
pause
exit /b 1
