"""Cria arquivos de exemplo "sujos" em dados/entrada/ para testar o sistema.

Inclui de propósito: espaços a mais, linhas vazias, linhas repetidas,
números no formato europeu (1.234,50), datas em formatos diferentes,
um outlier e linhas sem categoria clara.
"""
import json

import pandas as pd

from config import configuracoes as cfg


def gerar():
    pasta = cfg.PASTAS["entrada"]
    pasta.mkdir(parents=True, exist_ok=True)

    # 1) Vendas — CSV com ; e decimais com vírgula
    (pasta / "vendas_novembro.csv").write_text(
        "ID Venda;Data Venda;Cliente;Produto;Quantidade;Valor Total (€)\n"
        "1;01/11/2026;  Ana Silva ;Cimento 25kg;10;\"1.250,00\"\n"
        "2;02/11/2026;Bruno Costa;Tijolo;500;\"890,50\"\n"
        "3;03/11/2026;Carla Dias ;Desconto cliente fiel;1;\"-45,00\"\n"
        "3;03/11/2026;Carla Dias ;Desconto cliente fiel;1;\"-45,00\"\n"
        ";;;;;\n"
        "4;2026-11-04;Duarte Lopes;Fatura serviço;1;\"320,00\"\n"
        "5;05/11/2026;Eva Martins;Pedido online;3;\"210,90\"\n"
        "6;06/11/2026;Filipe Rocha;Pedido grande;2;\"98.000,00\"\n",
        encoding="utf-8",
    )

    # 2) Estoque — Excel
    pd.DataFrame({
        "Código Produto": ["P001", "P002", "P003", "P004", "P005"],
        "Descrição": ["Areia fina", "Lote parafusos", "Telha cerâmica", "Tinta branca 5L", "Luvas"],
        "Armazém": ["Lousado", "Famalicão", "Lousado", "Braga", "Braga"],
        "Stock Atual": [120, 3400, 800, 45, 60],
        "Data Inventário": ["10-11-2026", "10/11/2026", "2026-11-10", "10/11/2026", "11/11/2026"],
    }).to_excel(pasta / "inventario_armazem.xlsx", index=False)

    # 3) Arquivo misto — JSON com coluna categoria já preenchida em algumas linhas
    registos = [
        {"descricao": "Compra de argamassa para obra", "valor": "75,40", "categoria": ""},
        {"descricao": "Reposição de prateleira", "valor": "12,00", "categoria": "Estoque"},
        {"descricao": "Reunião com equipa de marketing", "valor": "0", "categoria": ""},
        {"descricao": "Licença de software anual", "valor": "1.200,00", "categoria": ""},
    ]
    (pasta / "registos_diversos.json").write_text(json.dumps(registos, ensure_ascii=False, indent=2),
                                                  encoding="utf-8")

    # 4) Assunto NOVO (não está na configuração) → o sistema cria a área "Dispositivos tecnológicos"
    pd.DataFrame({
        "Código": ["TEC-01", "TEC-02", "TEC-03", "TEC-04", "TEC-05", "TEC-06"],
        "Produto": ["Rato sem fios", "Teclado mecânico", "Monitor 27\"", "Auscultadores USB", "Webcam HD", "Teclado mecânico"],
        "Marca": ["Logi", "Keyo", "Vista", "Sonik", "Vista", "Keyo"],
        "Quantidade": [25, 12, 8, 30, 15, 12],
        "Preço Unitário (€)": ["19,90", "79,00", "229,00", "34,50", "49,90", "79,00"],
        "Data Compra": ["03/11/2026", "05/11/2026", "05/11/2026", "08/11/2026", "10/11/2026", "05/11/2026"],
    }).to_excel(pasta / "dispositivos_tecnologicos_nov2026.xlsx", index=False)

    # 5) Cópia do arquivo de vendas com outro nome → deve ser detetado como DUPLICADO
    (pasta / "vendas_novembro_copia.csv").write_bytes((pasta / "vendas_novembro.csv").read_bytes())

    print(f"Arquivos de exemplo criados em {pasta}:")
    for a in sorted(pasta.iterdir()):
        if not a.name.startswith("."):
            print("  -", a.name)
    print("\nAgora execute:  python main.py")


if __name__ == "__main__":
    gerar()
