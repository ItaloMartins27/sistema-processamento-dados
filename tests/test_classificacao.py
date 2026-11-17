"""Etapa 6 — classificação por área (Construção / Vendas / Estoque / Outros)."""
import pandas as pd

from config import configuracoes as cfg
from src.etapa_06_classificacao import classificador


def test_classifica_pelas_palavras_chave():
    df = pd.DataFrame({"descricao": ["Cimento 25kg para obra", "Fatura de venda ao cliente", "xyz sem pistas"]})
    grupos = classificador.classificar(df, "ficheiro.csv")
    assert "construcao" in grupos
    assert cfg.CATEGORIA_PADRAO in grupos                    # o que não se percebe vai para "outros"
    assert sum(len(g) for g in grupos.values()) == 3          # nenhuma linha se perde


def test_coluna_categoria_tem_prioridade():
    df = pd.DataFrame({"descricao": ["Cimento"], cfg.COLUNA_CATEGORIA: ["Estoque"]})
    grupos = classificador.classificar(df, "obra.csv")
    assert list(grupos) == ["estoque"]
