"""Modelo de dados do SGAT: a classe OrdemServico e as regras de valor.

Este arquivo não depende da interface gráfica, então pode ser testado sozinho.
"""

import math  # funções matemáticas; usamos math.isfinite para validar números

PENDENTE = "Pendente"  # situação inicial: equipamento recebido
EM_ANDAMENTO = "Em andamento"  # equipamento em manutenção
CONCLUIDO = "Concluído"  # serviço finalizado, aguardando a entrega
ENTREGUE = "Entregue"  # equipamento devolvido ao cliente

SITUACOES = [PENDENTE, EM_ANDAMENTO, CONCLUIDO, ENTREGUE]  # ordem do fluxo de atendimento

CAMPOS_OS = (  # nomes dos atributos de uma OS, usados ao salvar e ao validar importações
    "numero", "cliente", "telefone", "equipamento",
    "marca_modelo", "descricao", "valor", "situacao",
)


def converter_valor(texto):
    """Transforma o texto digitado em um número decimal válido.

    Aceita formatos como '150', '150,00' e '150.50'. Lança ValueError com
    uma mensagem clara quando o valor estiver vazio, for inválido ou negativo.
    """
    limpo = texto.strip().replace("R$", "").replace(" ", "").replace(",", ".")  # remove R$ e espaços e troca a vírgula decimal por ponto

    if not limpo:  # campo vazio não pode ser convertido
        raise ValueError("Informe o valor do serviço.")

    try:  # tenta converter o texto em número
        valor = float(limpo)
    except ValueError:  # o texto não representa um número
        raise ValueError("O valor deve ser numérico. Exemplo: 150,00") from None

    if not math.isfinite(valor):  # rejeita infinito e NaN, que float aceita mas não fazem sentido aqui
        raise ValueError("O valor informado não é válido.")

    if valor < 0:  # um serviço não pode ter valor negativo
        raise ValueError("O valor do serviço não pode ser negativo.")

    return round(valor, 2)  # arredonda para centavos


def formatar_valor(valor):
    """Escreve um número no padrão brasileiro, por exemplo 1500.5 vira '1.500,50'."""
    texto = f"{valor:,.2f}"  # formato americano com vírgula de milhar e ponto decimal
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")  # troca os separadores pelos brasileiros


class OrdemServico:
    """Uma ordem de serviço da assistência técnica."""

    def __init__(self, numero, cliente, telefone, equipamento,
                 marca_modelo, descricao, valor):
        """Cria uma OS nova. A situação começa sempre como Pendente."""
        self.numero = numero  # número único gerado pelo sistema
        self.cliente = cliente  # nome de quem trouxe o equipamento
        self.telefone = telefone  # contato do cliente
        self.equipamento = equipamento  # tipo de aparelho, como notebook ou impressora
        self.marca_modelo = marca_modelo  # marca e modelo do aparelho
        self.descricao = descricao  # relato do problema
        self.valor = valor  # valor cobrado pelo serviço
        self.situacao = PENDENTE  # toda nova OS começa como pendente

    def alterar_situacao(self, nova_situacao):
        """Troca a situação da OS, aceitando apenas situações conhecidas."""
        if nova_situacao not in SITUACOES:  # protege contra textos fora do fluxo
            raise ValueError(f"Situação inválida: {nova_situacao}")
        self.situacao = nova_situacao  # guarda a nova situação

    def exibir_informacoes(self):
        """Monta um texto com todos os dados da OS, para mostrar na tela."""
        return (
            f"OS: {self.numero:03d}\n"  # número com três dígitos, como 001
            f"Cliente: {self.cliente}\n"
            f"Telefone: {self.telefone}\n"
            f"Equipamento: {self.equipamento}\n"
            f"Marca/modelo: {self.marca_modelo}\n"
            f"Problema: {self.descricao}\n"
            f"Valor: R$ {formatar_valor(self.valor)}\n"  # valor já no formato brasileiro
            f"Situação: {self.situacao}\n"
        )

    def to_dict(self):
        """Converte a OS em dicionário simples, pronto para virar JSON."""
        return {campo: getattr(self, campo) for campo in CAMPOS_OS}  # pega cada atributo pelo nome

    @classmethod
    def from_dict(cls, dados):
        """Cria uma OS a partir de um dicionário, conferindo cada campo.

        É usada ao carregar o arquivo salvo e ao importar um .sgat. Lança
        ValueError se algum dado estiver ausente ou inválido.
        """
        if not isinstance(dados, dict):  # o registro precisa ser um dicionário
            raise ValueError("o registro está em formato inválido.")

        faltantes = [campo for campo in CAMPOS_OS if campo not in dados]  # campos que não vieram
        if faltantes:
            raise ValueError("campos ausentes: " + ", ".join(faltantes) + ".")

        numero = dados["numero"]
        if not isinstance(numero, int) or isinstance(numero, bool) or numero <= 0:  # número precisa ser inteiro positivo
            raise ValueError("número da OS inválido.")

        valor = dados["valor"]
        if (not isinstance(valor, (int, float)) or isinstance(valor, bool)  # precisa ser número
                or not math.isfinite(valor) or valor < 0):  # e não pode ser infinito nem negativo
            raise ValueError("valor do serviço inválido.")

        textos = ("cliente", "telefone", "equipamento", "marca_modelo", "descricao")
        if not all(isinstance(dados[campo], str) for campo in textos):  # todos os campos de texto devem ser str
            raise ValueError("campos de texto inválidos.")

        if dados["situacao"] not in SITUACOES:  # a situação precisa estar no fluxo
            raise ValueError("situação inválida.")

        ordem = cls(  # cria o objeto com os dados já validados
            numero=numero,
            cliente=dados["cliente"],
            telefone=dados["telefone"],
            equipamento=dados["equipamento"],
            marca_modelo=dados["marca_modelo"],
            descricao=dados["descricao"],
            valor=float(valor),  # garante float mesmo que o arquivo tenha um inteiro
        )
        ordem.situacao = dados["situacao"]  # restaura a situação salva, que o construtor não aceita como argumento
        return ordem
