"""Segurança de acesso do SGAT.

A senha do administrador nunca é gravada em texto puro. O arquivo guarda
apenas um "hash" (resumo criptográfico que não pode ser revertido) e um
"salt" (valor aleatório que torna cada hash único, mesmo para senhas iguais).
"""

import hashlib  # funções de hash criptográfico; usamos PBKDF2 com SHA-256
import hmac  # comparação de valores em tempo constante, evitando vazamento por tempo
import json  # leitura e escrita do arquivo de acesso no formato JSON
import os  # os.replace troca arquivos de forma atômica
import secrets  # gerador de números aleatórios seguros, usado para o salt
from pathlib import Path  # caminhos de arquivo independentes do sistema operacional

ALGORITMO = "pbkdf2_sha256"  # nome do método gravado no arquivo, para futuras trocas
ITERACOES = 200_000  # quantas vezes o hash é repetido; quanto maior, mais lento para um atacante
TAMANHO_MINIMO_SENHA = 8  # menor quantidade de caracteres aceita para a senha
TAMANHO_SALT = 16  # bytes aleatórios usados como salt
ARQUIVO_ACESSO = Path(__file__).resolve().with_name("acesso_sgat.json")  # arquivo na pasta do programa


def existe_admin(caminho=ARQUIVO_ACESSO):
    """Informa se a senha de administrador já foi criada.

    Retorna True quando o arquivo de acesso existe e não está vazio.
    """
    return caminho.exists() and caminho.stat().st_size > 0  # arquivo presente e com conteúdo


def _gerar_hash(senha, salt, iteracoes=ITERACOES):
    """Calcula o hash PBKDF2-SHA256 da senha combinada com o salt."""
    return hashlib.pbkdf2_hmac(  # função que aplica o PBKDF2
        "sha256",  # algoritmo de resumo usado internamente
        senha.encode("utf-8"),  # a senha precisa estar em bytes
        salt,  # salt aleatório que torna o resultado único
        iteracoes,  # número de repetições do cálculo
    )


def _validar_senha(senha, confirmacao):
    """Confere se a nova senha atende às regras e se foi digitada duas vezes igual.

    Lança ValueError com uma mensagem explicando o problema.
    """
    if len(senha) < TAMANHO_MINIMO_SENHA:  # senha curta demais é fácil de adivinhar
        raise ValueError(f"A senha deve ter pelo menos {TAMANHO_MINIMO_SENHA} caracteres.")
    if senha != confirmacao:  # a confirmação evita erro de digitação
        raise ValueError("As senhas digitadas não são iguais.")


def _gravar(senha, caminho):
    """Gera um salt novo, calcula o hash e grava no arquivo de acesso."""
    salt = secrets.token_bytes(TAMANHO_SALT)  # salt novo e aleatório para esta senha
    registro = {  # dados que vão para o arquivo
        "algoritmo": ALGORITMO,  # método usado para gerar o hash
        "iteracoes": ITERACOES,  # repetições usadas; fica salvo para verificar depois
        "salt": salt.hex(),  # salt convertido para texto hexadecimal
        "hash": _gerar_hash(senha, salt).hex(),  # resumo da senha em texto hexadecimal
    }
    temporario = caminho.with_name(caminho.name + ".tmp")  # arquivo auxiliar para escrita segura
    with open(temporario, "w", encoding="utf-8") as arquivo:  # abre o auxiliar para escrita
        json.dump(registro, arquivo, indent=2)  # grava o registro legível
    os.replace(temporario, caminho)  # troca o arquivo antigo pelo novo de uma só vez


def criar_admin(senha, confirmacao, caminho=ARQUIVO_ACESSO):
    """Cadastra a senha do administrador na primeira execução do programa."""
    if existe_admin(caminho):  # impede sobrescrever uma senha já existente
        raise ValueError("O administrador já foi cadastrado.")
    _validar_senha(senha, confirmacao)  # garante que a senha é aceitável
    _gravar(senha, caminho)  # salva o hash, nunca a senha em si


def verificar_senha(senha, caminho=ARQUIVO_ACESSO):
    """Informa se a senha digitada corresponde à senha cadastrada.

    Retorna False também quando o arquivo está ausente ou corrompido.
    """
    if not existe_admin(caminho):  # sem cadastro não há o que comparar
        return False
    try:
        with open(caminho, "r", encoding="utf-8") as arquivo:  # lê o registro salvo
            registro = json.load(arquivo)  # transforma o JSON em dicionário
        salt = bytes.fromhex(registro["salt"])  # volta o salt de texto para bytes
        esperado = bytes.fromhex(registro["hash"])  # volta o hash salvo para bytes
        iteracoes = int(registro["iteracoes"])  # usa as mesmas repetições do cadastro
    except (OSError, KeyError, TypeError, ValueError):  # arquivo ilegível ou adulterado
        return False
    calculado = _gerar_hash(senha, salt, iteracoes)  # hash da senha digitada com o mesmo salt
    return hmac.compare_digest(calculado, esperado)  # compara de forma segura


def alterar_senha(atual, nova, confirmacao, caminho=ARQUIVO_ACESSO):
    """Troca a senha do administrador, exigindo a senha atual."""
    if not verificar_senha(atual, caminho):  # só quem sabe a senha atual pode trocá-la
        raise ValueError("A senha atual está incorreta.")
    _validar_senha(nova, confirmacao)  # a nova senha também precisa ser válida
    _gravar(nova, caminho)  # grava o novo hash com um salt novo
