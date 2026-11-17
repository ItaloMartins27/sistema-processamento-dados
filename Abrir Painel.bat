@echo off
rem Duplo clique para abrir o painel (Windows).
rem Na primeira vez prepara tudo sozinho (pode demorar 1-2 minutos).
cd /d "%~dp0"
chcp 65001 >nul
echo.
echo   A abrir o Painel de Gestao...
echo   (deixe esta janela aberta enquanto usa o painel - para fechar: Ctrl+C)
echo.
set "PY="
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  where python >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if not defined PY goto sem_python
if not exist ".venv\Scripts\python.exe" (
  echo   Primeira utilizacao: a preparar o ambiente...
  %PY% -m venv .venv || goto falhou
)
".venv\Scripts\python.exe" -c "import pandas, openpyxl, turso" >nul 2>nul
if errorlevel 1 (
  echo   A instalar as bibliotecas necessarias...
  ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto falhou
)
".venv\Scripts\python.exe" main.py painel %MODO_PAINEL%
pause
exit /b 0
:sem_python
echo   Python 3 nao encontrado. Instale em https://www.python.org/downloads/
echo   (marque a opcao "Add Python to PATH" durante a instalacao)
pause
exit /b 1
:falhou
echo   Nao foi possivel preparar o painel (sem internet?).
pause
exit /b 1
