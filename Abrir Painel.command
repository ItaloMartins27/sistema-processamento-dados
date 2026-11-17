#!/bin/bash
# Duplo clique para abrir o painel (Mac).
# Na primeira vez prepara tudo sozinho (pode demorar 1-2 minutos).
cd "$(dirname "$0")" || exit 1
MODO="${MODO_PAINEL:-}"

echo ""
echo "  A abrir o Painel de Gestão…"
echo "  (deixe esta janela aberta enquanto usa o painel — para fechar: Ctrl+C)"
echo ""

if ! command -v python3 >/dev/null 2>&1; then
  osascript -e 'display alert "Falta instalar o Python" message "Instale o Python 3 em python.org e volte a abrir este ficheiro."' >/dev/null 2>&1
  echo "  Python 3 não encontrado. Instale em https://www.python.org/downloads/"
  read -r -p "  Carregue Enter para fechar…"
  exit 1
fi

if [ ! -x .venv/bin/python ]; then
  echo "  Primeira utilização: a preparar o ambiente…"
  python3 -m venv .venv || { read -r -p "  Não foi possível preparar. Enter para fechar…"; exit 1; }
fi
if ! .venv/bin/python -c "import pandas, openpyxl, turso" >/dev/null 2>&1; then
  echo "  A instalar as bibliotecas necessárias…"
  .venv/bin/python -m pip install -q --upgrade pip >/dev/null 2>&1
  .venv/bin/python -m pip install -q -r requirements.txt || { read -r -p "  Falhou a instalação (sem internet?). Enter para fechar…"; exit 1; }
fi

.venv/bin/python main.py painel $MODO
