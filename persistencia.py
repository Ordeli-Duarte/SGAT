"""Persistência local do SGAT.

Grava ordens de serviço, configurações de tema e a logo no arquivo
dados_sgat.json, na pasta do programa. O arquivo é lido sempre que a
aplicação abre, então os dados continuam disponíveis entre execuções.
"""

import json  # converte dicionários em texto JSON e vice-versa
import os  # os.replace troca arquivos de forma atômica
import re  # expressões regulares, usadas para validar o formato da cor
from datetime import datetime  # data e hora do último salvamento
from pathlib import Path  # caminho do arquivo independente do sistema operacional

from models import OrdemServico  # classe que transforma registros em objetos

APLICATIVO = "SGAT"  # identificação gravada no arquivo
FORMATO = 1  # versão do formato; mudar isso invalida arquivos antigos de propósito
ARQUIVO_DADOS = Path(__file__).resolve().with_name("dados_sgat.json")  # caminho do arquivo principal
ARQUIVO_CORROMPIDO = "dados_sgat_corrompido.json"  # nome da cópia guardada quando o arquivo está ilegível

_REGEX_COR = re.compile(r"^#[0-9A-Fa-f]{6}$")  # aceita cores no formato #RRGGBB
_TEMAS_VALIDOS = ("Claro", "Escuro", "Personalizado")  # nomes de tema aceitos
_COR_PADRAO = "#1F6FEB"  # cor usada quando não há cor personalizada válida


def salvar(ordens, proximo_numero, configuracoes, caminho=ARQUIVO_DADOS):
    """Grava o estado atual no arquivo de dados.

    Escreve primeiro num arquivo temporário e só depois o substitui, assim
    uma interrupção no meio do processo não deixa o arquivo pela metade.
    """
    conteudo = {  # tudo o que precisa ser recuperado na próxima abertura
        "aplicativo": APLICATIVO,  # identifica o programa
        "formato": FORMATO,  # versão do formato
        "salvo_em": datetime.now().isoformat(timespec="seconds"),  # momento do salvamento
        "proximo_numero": proximo_numero,  # próximo número de OS
        "configuracoes": configuracoes,  # tema, cor personalizada e logo
        "ordens": [o.to_dict() for o in ordens],  # cada OS convertida em dicionário
    }
    temporario = caminho.with_name(caminho.name + ".tmp")  # arquivo auxiliar de escrita
    with open(temporario, "w", encoding="utf-8") as arquivo:  # abre o auxiliar para gravar
        json.dump(conteudo, arquivo, ensure_ascii=False, indent=2)  # grava com acentos e recuo legível
    os.replace(temporario, caminho)  # substitui o arquivo antigo pelo novo


def carregar(caminho=ARQUIVO_DADOS):
    """Lê o arquivo e devolve (ordens, proximo_numero, configuracoes).

    Se o arquivo não existir, devolve um estado vazio. Se estiver corrompido,
    ele é movido para uma cópia de segurança e é lançado ValueError.
    """
    if not caminho.exists():  # primeira execução: nada salvo ainda
        return [], 1, {}

    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:  # abre para leitura
            conteudo = json.load(arquivo)  # transforma o texto em dicionário

        if (not isinstance(conteudo, dict)  # o conteúdo precisa ser um dicionário
                or conteudo.get("aplicativo") != APLICATIVO  # com a identificação certa
                or conteudo.get("formato") != FORMATO):  # e a versão compatível
            raise ValueError("cabeçalho inválido")

        ordens = [OrdemServico.from_dict(r) for r in conteudo["ordens"]]  # valida e cria cada OS

        maior = max((o.numero for o in ordens), default=0)  # maior número existente
        proximo = max(int(conteudo.get("proximo_numero", 1)), maior + 1)  # nunca reaproveita números
        configuracoes = _validar_configuracoes(conteudo.get("configuracoes", {}))  # confere tema, cor e logo
        return ordens, proximo, configuracoes

    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):  # qualquer falha de leitura
        _guardar_copia_corrompida(caminho)  # preserva o arquivo problemático
        raise ValueError(
            "O arquivo de dados salvo estava corrompido. Uma cópia foi guardada "
            f"como {ARQUIVO_CORROMPIDO} e o sistema iniciou sem dados."
        ) from None


def _validar_configuracoes(config):
    """Garante que as configurações lidas tenham valores aceitáveis.

    Valores inválidos são trocados por padrões, sem interromper o programa.
    """
    if not isinstance(config, dict):  # se não for dicionário, usa padrões
        config = {}
    tema = config.get("nome_tema", "Claro")  # tema salvo ou Claro
    cor = config.get("cor_personalizada", _COR_PADRAO)  # cor salva ou a padrão
    logo = config.get("logo")  # logo em base64, ou None
    return {
        "nome_tema": tema if tema in _TEMAS_VALIDOS else "Claro",  # descarta nomes desconhecidos
        "cor_personalizada": cor if isinstance(cor, str) and _REGEX_COR.match(cor) else _COR_PADRAO,  # descarta cores mal formatadas
        "logo": logo if isinstance(logo, str) and logo else None,  # aceita só texto não vazio
    }


def _guardar_copia_corrompida(caminho):
    """Renomeia o arquivo ilegível, para não perder o conteúdo nem bloquear o programa."""
    try:
        os.replace(caminho, caminho.with_name(ARQUIVO_CORROMPIDO))  # move para a cópia de segurança
    except OSError:  # se nem isso der certo, o programa segue mesmo assim
        pass
