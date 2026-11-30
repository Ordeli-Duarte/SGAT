"""Exportação e importação dos dados do SGAT.

Exportação: Excel (.xlsx), texto (.txt), PDF (.pdf) e o formato próprio do
programa (.sgat). A importação aceita somente o formato .sgat, para evitar
que arquivos estranhos sejam lidos como se fossem dados do sistema.
"""

import json  # leitura e escrita do formato .sgat
from datetime import datetime  # data e hora nos cabeçalhos dos arquivos gerados
from xml.sax.saxutils import escape  # protege caracteres como < e & dentro do PDF

from models import CONCLUIDO, ENTREGUE, SITUACOES, OrdemServico, formatar_valor  # regras e formatação do modelo

APLICATIVO = "SGAT"  # identificação gravada dentro dos arquivos .sgat
VERSAO_FORMATO = 1  # versão do formato .sgat
MSG_DEPENDENCIA = (  # mensagem mostrada quando openpyxl ou reportlab não estão instalados
    "Esta exportação precisa de uma biblioteca extra.\n"
    "Instale com: pip install -r requirements.txt"
)

CABECALHO = [  # títulos das colunas nas planilhas e no PDF
    "OS", "Cliente", "Telefone", "Equipamento",
    "Marca/modelo", "Problema", "Valor (R$)", "Situação",
]

FORMATOS = {  # cada formato: (texto do botão, extensão do arquivo, filtro da janela de salvar)
    "xlsx": ("Planilha Excel (.xlsx)", ".xlsx", [("Planilha Excel", "*.xlsx")]),
    "txt": ("Texto simples (.txt)", ".txt", [("Arquivo de texto", "*.txt")]),
    "pdf": ("Documento PDF (.pdf)", ".pdf", [("Documento PDF", "*.pdf")]),
    "sgat": ("Arquivo do SGAT (.sgat)", ".sgat", [("Arquivo SGAT", "*.sgat")]),
}


def exportar(ordens, caminho, formato):
    """Grava as ordens no arquivo indicado, no formato escolhido."""
    exportadores = {  # associa cada formato à função que sabe gravá-lo
        "xlsx": _exportar_xlsx,
        "txt": _exportar_txt,
        "pdf": _exportar_pdf,
        "sgat": _exportar_sgat,
    }
    if formato not in exportadores:  # formato desconhecido não tem como ser gravado
        raise ValueError(f"Formato desconhecido: {formato}")
    exportadores[formato](ordens, caminho)  # chama a função correspondente


def _linhas(ordens):
    """Transforma cada OS em uma lista de valores na mesma ordem do cabeçalho."""
    return [
        [o.numero, o.cliente, o.telefone, o.equipamento,  # dados de identificação
         o.marca_modelo, o.descricao, o.valor, o.situacao]  # dados do serviço
        for o in ordens  # uma linha para cada OS
    ]


def _totais(ordens):
    """Calcula a quantidade de OS e os dois valores financeiros do sistema."""
    finalizados = [o for o in ordens if o.situacao in (CONCLUIDO, ENTREGUE)]  # OS concluídas ou entregues
    return (
        len(ordens),  # quantidade total de OS
        round(sum(o.valor for o in ordens), 2),  # soma de todos os valores
        round(sum(o.valor for o in finalizados), 2),  # soma só dos finalizados
    )


def _exportar_xlsx(ordens, caminho):
    """Cria uma planilha Excel com a lista de OS e uma aba de resumo."""
    try:  # openpyxl é uma biblioteca externa e pode não estar instalada
        from openpyxl import Workbook  # cria o arquivo Excel
        from openpyxl.styles import Alignment, Font, PatternFill  # estilos das células
    except ImportError:
        raise ImportError(MSG_DEPENDENCIA) from None

    wb = Workbook()  # arquivo novo com uma aba
    ws = wb.active  # referência à primeira aba
    ws.title = "Ordens de Serviço"  # nome da aba principal
    ws.append(CABECALHO)  # primeira linha com os títulos
    for celula in ws[1]:  # estiliza cada título
        celula.font = Font(bold=True, color="FFFFFF")  # texto branco em negrito
        celula.fill = PatternFill("solid", fgColor="1F3A5F")  # fundo azul escuro
        celula.alignment = Alignment(horizontal="center", vertical="center")  # centralizado

    for linha in _linhas(ordens):  # adiciona cada OS como uma linha
        ws.append(linha)
    for celula in ws["G"][1:]:  # coluna G é o valor; [1:] pula o título
        celula.number_format = '"R$" #,##0.00'  # exibe como moeda

    for coluna, largura in zip("ABCDEFGH", [8, 24, 16, 18, 20, 40, 14, 16]):  # define a largura de cada coluna
        ws.column_dimensions[coluna].width = largura
    ws.freeze_panes = "A2"  # mantém o título visível ao rolar
    ws.auto_filter.ref = ws.dimensions  # ativa filtros nos títulos

    total, valor_total, valor_finalizados = _totais(ordens)  # números do resumo
    resumo = wb.create_sheet("Resumo")  # segunda aba com os indicadores
    resumo.append(["Indicador", "Valor"])  # título da aba de resumo
    resumo.append(["Total de OS", total])  # quantidade total
    for situacao in SITUACOES:  # uma linha por situação
        resumo.append([f"Situação: {situacao}", sum(1 for o in ordens if o.situacao == situacao)])
    resumo.append(["Valor total (R$)", valor_total])  # soma geral
    resumo.append(["Concluídos e entregues (R$)", valor_finalizados])  # soma dos finalizados
    resumo.cell(row=resumo.max_row - 1, column=2).number_format = '"R$" #,##0.00'  # formata a penúltima linha como moeda
    resumo.cell(row=resumo.max_row, column=2).number_format = '"R$" #,##0.00'  # formata a última linha como moeda
    resumo.column_dimensions["A"].width = 32  # largura da coluna de rótulos
    resumo.column_dimensions["B"].width = 18  # largura da coluna de valores
    for celula in resumo[1]:  # estiliza o título do resumo
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = PatternFill("solid", fgColor="1F3A5F")

    wb.save(caminho)  # grava o arquivo no disco


def _exportar_txt(ordens, caminho):
    """Grava um relatório em texto simples, com tabela e detalhes de cada OS."""
    cabecalho = f"{'OS':<5}{'Cliente':<20}{'Equipamento':<16}{'Situação':<16}{'Valor':>14}"  # títulos alinhados em colunas
    linhas = [  # começa o relatório
        "MainTech Informática - Ordens de Serviço",  # título
        f"Gerado em {datetime.now():%d/%m/%Y %H:%M}",  # data de geração
        "",  # linha em branco
        cabecalho,  # títulos da tabela
        "-" * len(cabecalho),  # linha separadora com o mesmo tamanho dos títulos
    ]
    for o in ordens:  # uma linha da tabela por OS
        linhas.append(
            f"{o.numero:03d}  {o.cliente[:18]:<20}{o.equipamento[:14]:<16}"  # número, cliente e equipamento
            f"{o.situacao:<16}{('R$ ' + formatar_valor(o.valor)):>14}"  # situação e valor alinhado à direita
        )

    total, valor_total, valor_finalizados = _totais(ordens)  # totais do rodapé
    linhas += [  # resumo no final da tabela
        "",
        f"Total de OS: {total}",
        f"Valor total: R$ {formatar_valor(valor_total)}",
        f"Concluídos e entregues: R$ {formatar_valor(valor_finalizados)}",
        "",
        "Detalhes",
        "=" * 40,  # linha de separação da seção de detalhes
    ]
    for o in ordens:  # detalhes completos de cada OS
        linhas.append(o.exibir_informacoes())  # texto com todos os campos da OS
        linhas.append("-" * 40)  # separador entre OS

    with open(caminho, "w", encoding="utf-8") as arquivo:  # abre o arquivo para escrita
        arquivo.write("\n".join(linhas))  # junta as linhas com quebras de linha


def _exportar_pdf(ordens, caminho):
    """Gera um PDF em paisagem com a tabela de OS e um resumo financeiro."""
    try:  # reportlab é uma biblioteca externa e pode não estar instalada
        from reportlab.lib import colors  # cores do PDF
        from reportlab.lib.pagesizes import A4, landscape  # tamanho da página
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # estilos de texto
        from reportlab.platypus import (Paragraph, SimpleDocTemplate, Spacer,  # elementos do documento
                                        Table, TableStyle)
    except ImportError:
        raise ImportError(MSG_DEPENDENCIA) from None

    estilos = getSampleStyleSheet()  # estilos padrão do reportlab
    estilo_celula = ParagraphStyle("celula", parent=estilos["Normal"], fontSize=8, leading=10)  # texto pequeno das células
    estilo_cabecalho = ParagraphStyle("cabecalho", parent=estilo_celula, textColor=colors.white, fontName="Helvetica-Bold")  # títulos brancos em negrito

    dados = [[Paragraph(escape(titulo), estilo_cabecalho) for titulo in CABECALHO]]  # primeira linha da tabela com os títulos
    for o in ordens:  # uma linha por OS
        valores = [  # valores exibidos em cada coluna
            f"{o.numero:03d}", o.cliente, o.telefone, o.equipamento,
            o.marca_modelo, o.descricao, "R$ " + formatar_valor(o.valor), o.situacao,
        ]
        dados.append([Paragraph(escape(str(v)), estilo_celula) for v in valores])  # escapa e transforma cada valor em parágrafo

    tabela = Table(dados, colWidths=[36, 100, 76, 84, 100, 200, 72, 80], repeatRows=1)  # tabela com largura fixa por coluna; o título repete em cada página
    tabela.setStyle(TableStyle([  # aparência da tabela
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),  # fundo azul no título
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D9DFEA")),  # grade fina
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F5F9")]),  # linhas alternadas
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),  # conteúdo centralizado verticalmente
        ("TOPPADDING", (0, 0), (-1, -1), 4),  # espaço acima do conteúdo
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),  # espaço abaixo do conteúdo
    ]))

    total, valor_total, valor_finalizados = _totais(ordens)  # totais para o rodapé
    resumo = (  # texto do rodapé com marcações de negrito
        f"<b>Total de OS:</b> {total} &nbsp;&nbsp; "
        f"<b>Valor total:</b> R$ {formatar_valor(valor_total)} &nbsp;&nbsp; "
        f"<b>Concluídos e entregues:</b> R$ {formatar_valor(valor_finalizados)}"
    )

    documento = SimpleDocTemplate(  # arquivo PDF em paisagem com margens de 30 pontos
        caminho, pagesize=landscape(A4),
        leftMargin=30, rightMargin=30, topMargin=30, bottomMargin=30,
        title="Ordens de Serviço - MainTech Informática",  # título guardado no arquivo
    )
    documento.build([  # elementos na ordem em que aparecem na página
        Paragraph("<b>MainTech Informática - Ordens de Serviço</b>", estilos["Title"]),  # título
        Paragraph(f"Gerado em {datetime.now():%d/%m/%Y %H:%M}", estilos["Normal"]),  # data
        Spacer(1, 12),  # espaço vertical
        tabela,  # a tabela de OS
        Spacer(1, 12),  # espaço antes do resumo
        Paragraph(resumo, estilos["Normal"]),  # resumo financeiro
    ])


def _exportar_sgat(ordens, caminho):
    """Grava as ordens no formato .sgat (JSON com identificação do programa)."""
    conteudo = {  # estrutura do arquivo
        "aplicativo": APLICATIVO,  # identifica o programa
        "formato": VERSAO_FORMATO,  # versão do formato
        "exportado_em": datetime.now().isoformat(timespec="seconds"),  # momento da exportação
        "ordens": [o.to_dict() for o in ordens],  # cada OS como dicionário
    }
    with open(caminho, "w", encoding="utf-8") as arquivo:  # abre para escrita em UTF-8
        json.dump(conteudo, arquivo, ensure_ascii=False, indent=2)  # grava com acentos e recuo legível


def importar_sgat(caminho):
    """Lê um arquivo .sgat e devolve a lista de OS validadas.

    Lança ValueError com uma mensagem clara se o arquivo não for um .sgat
    válido. Nada é alterado no sistema aqui; quem chama decide o que fazer.
    """
    if not caminho.lower().endswith(".sgat"):  # aceita somente a extensão do programa
        raise ValueError("Selecione um arquivo com extensão .sgat.")

    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:  # abre para leitura
            conteudo = json.load(arquivo)  # converte o texto em dicionário
    except (OSError, json.JSONDecodeError):  # arquivo inacessível ou texto que não é JSON
        raise ValueError("Não foi possível ler o arquivo. Verifique se ele foi gerado pelo SGAT.") from None

    if not isinstance(conteudo, dict) or conteudo.get("aplicativo") != APLICATIVO:  # confere a identificação
        raise ValueError("Este arquivo não foi gerado pelo SGAT.")
    if conteudo.get("formato") != VERSAO_FORMATO:  # confere a versão do formato
        raise ValueError("A versão deste arquivo não é compatível com esta versão do SGAT.")

    registros = conteudo.get("ordens")  # lista de OS dentro do arquivo
    if not isinstance(registros, list):  # precisa ser uma lista
        raise ValueError("O arquivo não contém uma lista de ordens válida.")

    ordens, numeros = [], set()  # lista de resultado e conjunto para detectar números repetidos
    for indice, registro in enumerate(registros, start=1):  # numera os registros a partir de 1
        try:
            ordem = OrdemServico.from_dict(registro)  # valida e cria a OS
        except ValueError as erro:  # registro inválido: informa qual foi
            raise ValueError(f"Registro {indice} inválido: {erro}") from None
        if ordem.numero in numeros:  # o mesmo número não pode aparecer duas vezes
            raise ValueError(f"O número de OS {ordem.numero:03d} aparece mais de uma vez no arquivo.")
        numeros.add(ordem.numero)  # registra o número como já usado
        ordens.append(ordem)  # adiciona à lista final
    return ordens
