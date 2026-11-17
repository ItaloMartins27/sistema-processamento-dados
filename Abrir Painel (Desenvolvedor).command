#!/bin/bash
# Duplo clique para abrir o painel em MODO DESENVOLVEDOR (pode editar a base de dados).
cd "$(dirname "$0")" || exit 1
MODO_PAINEL="--dev" exec "./Abrir Painel.command"
