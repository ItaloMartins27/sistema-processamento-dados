"""Etapa 5 — tratamento e limpeza dos dados."""
import pandas as pd

from src.etapa_05_limpeza import limpeza


def test_limpeza_corrige_formatos_e_remove_lixo():
    df = pd.DataFrame({
        "Nome Cliente": ["  Ana   Silva ", "Bruno", "Bruno", None],
        "Valor Total (€)": ["1.234,50", "10,00", "10,00", None],
        "Data Venda": ["01/11/2026", "2026-11-02", "2026-11-02", None],
    })
    limpo, relatorio = limpeza.limpar(df)

    assert list(limpo.columns[:3]) == ["nome_cliente", "valor_total", "data_venda"]
    assert len(limpo) == 2                                   # 1 duplicada + 1 vazia removidas
    assert limpo.loc[0, "nome_cliente"] == "Ana Silva"        # espaços a mais
    assert limpo.loc[0, "valor_total"] == 1234.5              # formato europeu → número
    assert limpo.loc[0, "data_venda"] == "2026-11-01"         # data dd/mm/aaaa → ISO
    assert relatorio["linhas_antes"] == 4 and relatorio["linhas_depois"] == 2


def test_outliers_sao_marcados_mas_nao_apagados():
    df = pd.DataFrame({"valor": [10, 11, 12, 13, 14, 9000]})
    limpo, _ = limpeza.limpar(df)
    assert len(limpo) == 6
    assert limpo["outlier"].tolist() == [0, 0, 0, 0, 0, 1]
