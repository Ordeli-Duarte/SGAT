"""SGAT - Sistema de Gerenciamento de Assistência Técnica.

Ponto de entrada e janela principal. Ao executar este arquivo:
1. A tela de acesso pede a senha (ou cria a senha na primeira vez).
2. Se o acesso for liberado, os dados salvos são carregados.
3. A janela principal é exibida dentro de uma área rolável.

Não há input() nem print(): todas as interações são feitas pela janela.
"""

import tkinter as tk  # biblioteca gráfica padrão
from tkinter import messagebox, ttk  # caixas de diálogo e widgets ttk

import logo  # logo da empresa: conversão e miniatura
import persistencia  # leitura e gravação dos dados
from configuracoes import JanelaConfiguracoes  # janela de configurações
from models import (  # regras e constantes do modelo
    CONCLUIDO,
    EM_ANDAMENTO,
    ENTREGUE,
    PENDENTE,
    SITUACOES,
    OrdemServico,
    converter_valor,
    formatar_valor,
)
from rolagem import AreaRolavel  # área com barras de rolagem
from tela_acesso import JanelaAcesso  # tela de login e de criação da senha
from temas import (  # estilo visual compartilhado
    FONTE,
    FONTE_MONO,
    FONTE_TITULO,
    TEMAS,
    aplicar_tema_arvore,
    com_papel,
    configurar_estilo_global,
    criar_botao,
    tema_personalizado,
)

NOME_EMPRESA = "MainTech Informática"  # nome exibido no cabeçalho
COR_PERSONALIZADA_INICIAL = "#1F6FEB"  # cor usada antes de o usuário escolher uma


class AplicacaoSGAT(tk.Tk):
    """Janela principal: cadastro, consulta, operações, indicadores e configurações."""

    def __init__(self):
        """Carrega os dados, monta a interface e aplica o tema."""
        super().__init__()  # cria a janela raiz
        self.title(f"{NOME_EMPRESA} - Gerenciamento de Ordens de Serviço")  # título da janela
        self.geometry("960x800")  # tamanho inicial
        self.minsize(640, 520)  # tamanho mínimo; abaixo disso as barras de rolagem aparecem para mostrar o restante

        self.ordens = []  # lista de objetos OrdemServico
        self.proximo_numero = 1  # número da próxima OS; só cresce
        self.nome_tema = "Claro"  # tema em uso
        self.tema = TEMAS["Claro"]  # cores em uso
        self.cor_personalizada = COR_PERSONALIZADA_INICIAL  # última cor da roda
        self.logo_base64 = None  # logo guardada em texto, ou None se não houver
        self._foto_logo = None  # miniatura da logo, guardada para não ser apagada pelo coletor de lixo

        self.alteracoes_pendentes = False  # True quando algo mudou desde o último salvamento
        self.janela_config = None  # janela de configurações, se estiver aberta
        self.campos = {}  # campos do formulário pelo nome
        self.indicadores = {}  # rótulos dos indicadores pelo nome

        erro_carregamento = self._carregar_dados()  # lê o arquivo salvo, se houver

        self._criar_cabecalho()  # faixa do topo com a logo
        self._criar_mensagem()  # barra de mensagens do rodapé
        self._criar_corpo()  # área principal rolável

        self.listar_todas()  # preenche a listagem
        self.atualizar_indicadores()  # calcula os números
        self.atualizar_logo()  # mostra a logo, se houver
        self.aplicar_tudo()  # aplica o tema

        self.protocol("WM_DELETE_WINDOW", self.ao_fechar)  # o botão de fechar verifica alterações
        self.bind("<Control-s>", lambda evento: self.salvar_dados())  # Ctrl+S salva

        if erro_carregamento:  # arquivo corrompido: avisa depois que a janela aparecer
            self.after(300, lambda: messagebox.showwarning("Dados não carregados", erro_carregamento, parent=self))
        elif self.ordens:  # dados carregados normalmente
            self.mostrar_mensagem(f"{len(self.ordens)} OS carregadas do último salvamento.")

    # ------------------------------------------------------------------
    # Carregamento e salvamento
    # ------------------------------------------------------------------

    def _carregar_dados(self):
        """Lê o arquivo salvo e preenche o estado da aplicação.

        Retorna a mensagem de erro, ou None se tudo foi carregado.
        """
        try:
            ordens, proximo, configuracoes = persistencia.carregar()  # lê e valida
        except ValueError as erro:  # arquivo corrompido: a persistência já o moveu
            return str(erro)

        self.ordens = ordens  # OS carregadas
        self.proximo_numero = proximo  # próximo número disponível
        self.cor_personalizada = configuracoes.get("cor_personalizada", COR_PERSONALIZADA_INICIAL)  # cor da roda
        self.nome_tema = configuracoes.get("nome_tema", "Claro")  # tema salvo
        self.logo_base64 = configuracoes.get("logo")  # logo salva
        if self.nome_tema in TEMAS:  # tema pronto
            self.tema = TEMAS[self.nome_tema]
        else:  # tema personalizado gera a paleta a partir da cor salva
            self.tema = tema_personalizado(self.cor_personalizada)
        return None  # sem erro

    def salvar_dados(self):
        """Grava ordens, configurações e logo. Retorna True se deu certo."""
        try:
            persistencia.salvar(  # grava o estado atual
                self.ordens,
                self.proximo_numero,
                {  # configurações que precisam sobreviver ao fechamento
                    "nome_tema": self.nome_tema,
                    "cor_personalizada": self.cor_personalizada,
                    "logo": self.logo_base64,
                },
            )
        except OSError as erro:  # falha de disco ou permissão
            messagebox.showerror("Erro ao salvar", f"Não foi possível salvar os dados.\n\n{erro}", parent=self)
            return False

        self.alteracoes_pendentes = False  # tudo gravado
        self._atualizar_status_config()  # atualiza o rodapé das configurações
        self.mostrar_mensagem("Dados salvos com sucesso.")  # confirma
        return True

    def _marcar_alteracao(self):
        """Registra que há mudanças ainda não salvas."""
        self.alteracoes_pendentes = True  # lembra que há algo a salvar
        self._atualizar_status_config()  # reflete na janela de configurações

    def _atualizar_status_config(self):
        """Pede à janela de configurações, se estiver aberta, que atualize o status."""
        if self.janela_config is not None:  # só existe se aberta
            self.janela_config.atualizar_status()

    def ao_fechar(self):
        """Ao fechar, pergunta se deve salvar quando houver alterações pendentes."""
        if self.alteracoes_pendentes:  # há algo não salvo
            resposta = messagebox.askyesnocancel(
                "Alterações não salvas",
                "Há alterações que ainda não foram salvas.\nDeseja salvar antes de sair?",
                parent=self,
            )
            if resposta is None:  # cancelou: não fecha
                return
            if resposta and not self.salvar_dados():  # quis salvar mas falhou: não fecha
                return
        self.destroy()  # fecha

    # ------------------------------------------------------------------
    # Montagem da interface
    # Cada contêiner usa apenas um gerenciador de layout (pack OU grid).
    # ------------------------------------------------------------------

    def _criar_cabecalho(self):
        """Cria a faixa do topo: logo à esquerda, nome da empresa e botão de configurações."""
        cabecalho = com_papel(tk.Frame(self), "cabecalho")  # faixa colorida
        cabecalho.pack(fill="x")  # ocupa a largura

        moldura = com_papel(tk.Frame(cabecalho, width=logo.TAMANHO_CABECALHO, height=logo.TAMANHO_CABECALHO), "cabecalho")  # espaço reservado da logo
        moldura.pack_propagate(False)  # mantém o tamanho fixo mesmo sem imagem
        moldura.pack(side="left", padx=(22, 12), pady=12)  # à esquerda do cabeçalho
        self.lbl_logo = com_papel(tk.Label(moldura), "cabecalho")  # rótulo da logo; sem eventos, portanto não é clicável
        self.lbl_logo.pack(expand=True)  # centralizado dentro da moldura

        textos = com_papel(tk.Frame(cabecalho), "cabecalho")  # agrupa os dois textos
        textos.pack(side="left", pady=16)  # ao lado da logo
        com_papel(tk.Label(textos, text=NOME_EMPRESA.upper(), font=FONTE_TITULO), "cabecalho").pack(anchor="w")  # nome da empresa
        com_papel(tk.Label(textos, text="Gerenciamento de ordens de serviço"), "cabecalho_sub").pack(anchor="w")  # subtítulo

        criar_botao(cabecalho, "⚙  Configurações", self.abrir_configuracoes, "secundario", 16).pack(side="right", padx=22)  # botão à direita

    def _criar_mensagem(self):
        """Cria a barra de mensagens fixa embaixo da janela."""
        # Criada antes da área rolável, para o pack reservar o espaço do rodapé.
        self.lbl_mensagem = com_papel(tk.Label(self, text="Pronto para começar.", anchor="w", padx=18, pady=10), "mensagem")  # texto da barra
        self.lbl_mensagem.estado = "sucesso"  # cor inicial de sucesso
        self.lbl_mensagem.pack(fill="x", side="bottom")  # fixa embaixo

    def _criar_corpo(self):
        """Cria a área principal rolável com as colunas de formulário, indicadores e consulta."""
        self.area = AreaRolavel(self)  # área com barras de rolagem
        self.area.pack(fill="both", expand=True)  # ocupa o espaço entre o cabeçalho e o rodapé

        corpo = com_papel(tk.Frame(self.area.interior, padx=18, pady=16), "fundo")  # conteúdo com margens
        corpo.pack(fill="both", expand=True)  # preenche o interior da área
        corpo.columnconfigure(1, weight=1)  # a coluna da consulta cresce
        corpo.rowconfigure(0, weight=1)  # a linha cresce

        esquerda = com_papel(tk.Frame(corpo), "fundo")  # coluna da esquerda
        esquerda.grid(row=0, column=0, sticky="n")  # colada no topo
        self._criar_formulario(esquerda)  # cadastro
        self._criar_indicadores(esquerda)  # indicadores

        self._criar_consulta(corpo)  # consulta à direita

    def _cartao(self, pai, titulo):
        """Cria um cartão com título. Retorna o cartão para receber o conteúdo."""
        cartao = com_papel(tk.Frame(pai, padx=16, pady=14), "cartao")  # caixa com contorno
        com_papel(tk.Label(cartao, text=titulo), "titulo").pack(anchor="w", pady=(0, 10))  # título
        return cartao

    def _criar_formulario(self, pai):
        """Cria o formulário de cadastro de uma nova OS."""
        cartao = self._cartao(pai, "Nova ordem de serviço")  # cartão com título
        cartao.pack(fill="x", pady=(0, 14))  # ocupa a largura da coluna

        grade = com_papel(tk.Frame(cartao), "interno")  # grade com rótulos e campos
        grade.pack(fill="x")  # ocupa o cartão
        grade.columnconfigure(1, weight=1)  # a coluna dos campos cresce

        campos_def = [  # (chave, rótulo) dos campos de uma linha
            ("cliente", "Cliente"),
            ("telefone", "Telefone"),
            ("equipamento", "Equipamento"),
            ("marca_modelo", "Marca/modelo"),
            ("valor", "Valor (R$)"),
        ]
        for linha, (chave, rotulo) in enumerate(campos_def):  # uma linha por campo
            com_papel(tk.Label(grade, text=rotulo, anchor="w"), "suave").grid(row=linha, column=0, sticky="w", pady=5)  # rótulo
            entrada = com_papel(tk.Entry(grade, width=28, font=FONTE), "entrada")  # campo
            entrada.grid(row=linha, column=1, sticky="ew", padx=(12, 0), pady=5, ipady=3)  # posiciona o campo
            self.campos[chave] = entrada  # guarda para ler no cadastro

        linha = len(campos_def)  # próxima linha
        com_papel(tk.Label(grade, text="Problema", anchor="w"), "suave").grid(row=linha, column=0, sticky="nw", pady=5)  # rótulo do problema
        self.txt_descricao = com_papel(tk.Text(grade, height=4, width=28, wrap="word", font=FONTE), "entrada")  # campo de várias linhas
        self.txt_descricao.grid(row=linha, column=1, sticky="ew", padx=(12, 0), pady=5)  # posiciona

        linha += 1  # linha da situação
        com_papel(tk.Label(grade, text=f"Situação inicial: {PENDENTE}", anchor="w"), "suave").grid(row=linha, column=0, columnspan=2, sticky="w", pady=(8, 4))  # informa a situação automática

        linha += 1  # linha dos botões
        botoes = com_papel(tk.Frame(grade), "interno")  # agrupa os botões
        botoes.grid(row=linha, column=0, columnspan=2, sticky="ew", pady=(8, 0))  # ocupa as duas colunas
        criar_botao(botoes, "Cadastrar OS", self.cadastrar_os, "primario", 16).pack(side="left")  # cadastrar
        criar_botao(botoes, "Limpar campos", self.limpar_formulario, "secundario", 16).pack(side="left", padx=8)  # limpar

    def _criar_indicadores(self, pai):
        """Cria o cartão com os indicadores de quantidade e de valores."""
        cartao = self._cartao(pai, "Indicadores")  # cartão com título
        cartao.pack(fill="x")  # ocupa a coluna

        grade = com_papel(tk.Frame(cartao), "interno")  # grade de blocos
        grade.pack(fill="x")  # ocupa o cartão
        grade.columnconfigure(0, weight=1, uniform="tile")  # duas colunas de mesmo tamanho
        grade.columnconfigure(1, weight=1, uniform="tile")

        itens = [  # (chave, rótulo, linha, coluna, colunas ocupadas)
            ("total", "Total de OS", 0, 0, 1),
            ("pendentes", "Pendentes", 0, 1, 1),
            ("andamento", "Em andamento", 1, 0, 1),
            ("concluidos", "Concluídos", 1, 1, 1),
            ("entregues", "Entregues", 2, 0, 1),
            ("valor_total", "Valor total dos serviços", 3, 0, 2),  # ocupa as duas colunas
            ("valor_finalizados", "Concluídos e entregues", 4, 0, 2),  # ocupa as duas colunas
        ]
        for chave, rotulo, linha, coluna, span in itens:  # cria cada bloco
            tile = com_papel(tk.Frame(grade), "tile")  # bloco de fundo próprio
            tile.grid(row=linha, column=coluna, columnspan=span, sticky="nsew", padx=4, pady=4, ipadx=10, ipady=6)  # posiciona
            com_papel(tk.Label(tile, text=rotulo, anchor="w"), "suave").pack(anchor="w")  # nome do indicador
            valor = com_papel(tk.Label(tile, text="0", anchor="w"), "numero")  # valor em destaque
            valor.pack(anchor="w")  # abaixo do nome
            self.indicadores[chave] = valor  # guarda para atualizar

    def _criar_consulta(self, pai):
        """Cria o cartão da direita: busca, listagem e operações sobre uma OS."""
        cartao = self._cartao(pai, "Consulta e operações")  # cartão com título
        cartao.grid(row=0, column=1, sticky="nsew", padx=(16, 0))  # ocupa a coluna da direita

        busca = com_papel(tk.Frame(cartao), "interno")  # linha da busca
        busca.pack(fill="x")  # ocupa a largura
        com_papel(tk.Label(busca, text="Nome ou número da OS"), "suave").pack(side="left")  # rótulo
        self.entry_busca = com_papel(tk.Entry(busca, width=22, font=FONTE), "entrada")  # campo de busca
        self.entry_busca.pack(side="left", padx=8, ipady=4)  # ao lado do rótulo
        self.entry_busca.bind("<Return>", lambda evento: self.pesquisar())  # Enter pesquisa
        criar_botao(busca, "Buscar", self.pesquisar, "primario", 9).pack(side="left")  # buscar
        criar_botao(busca, "Listar todas", self.listar_todas, "secundario", 12).pack(side="left", padx=6)  # listar tudo

        area = com_papel(tk.Frame(cartao), "interno")  # área da listagem
        area.pack(fill="both", expand=True, pady=12)  # cresce com a janela
        self.txt_lista = com_papel(tk.Text(area, height=14, font=FONTE_MONO, state="disabled", wrap="none"), "entrada")  # texto só de leitura
        barra = ttk.Scrollbar(area, orient="vertical", command=self.txt_lista.yview)  # barra de rolagem da listagem
        self.txt_lista.config(yscrollcommand=barra.set)  # o texto avisa a barra
        self.txt_lista.pack(side="left", fill="both", expand=True)  # texto à esquerda
        barra.pack(side="right", fill="y")  # barra à direita

        operacoes = com_papel(tk.Frame(cartao), "interno")  # área de operações
        operacoes.pack(fill="x")  # ocupa a largura
        com_papel(tk.Label(operacoes, text="Número da OS"), "suave").grid(row=0, column=0, sticky="w")  # rótulo
        self.entry_numero = com_papel(tk.Entry(operacoes, width=8, font=FONTE), "entrada")  # campo do número
        self.entry_numero.grid(row=0, column=1, sticky="w", padx=8, ipady=4)  # ao lado do rótulo
        com_papel(tk.Label(operacoes, text="Nova situação"), "suave").grid(row=0, column=2, sticky="w", padx=(12, 0))  # rótulo
        self.combo_situacao = ttk.Combobox(operacoes, values=SITUACOES, state="readonly", width=16, font=FONTE)  # lista de situações
        self.combo_situacao.grid(row=0, column=3, sticky="w", padx=8, ipady=3)  # ao lado do rótulo

        criar_botao(operacoes, "Alterar situação", self.alterar_situacao, "primario", 16).grid(row=1, column=0, columnspan=2, sticky="w", pady=(12, 0))  # alterar
        criar_botao(operacoes, "Remover OS", self.remover_os, "perigo", 12).grid(row=1, column=2, columnspan=2, sticky="w", padx=(12, 0), pady=(12, 0))  # remover

    # ------------------------------------------------------------------
    # Logo
    # ------------------------------------------------------------------

    def atualizar_logo(self):
        """Mostra a logo no cabeçalho. Sem logo, o espaço fica vazio e invisível."""
        foto = logo.base64_para_foto(self.logo_base64, logo.TAMANHO_CABECALHO) if self.logo_base64 else None  # miniatura da logo
        self._foto_logo = foto  # guarda a referência para a imagem não sumir
        self.lbl_logo.config(image=foto if foto else "")  # mostra a imagem, ou limpa o rótulo

    def definir_logo(self, imagem):
        """Recebe uma imagem já recortada, converte e registra como logo."""
        self.logo_base64 = logo.imagem_para_base64(imagem)  # guarda em texto
        self.atualizar_logo()  # atualiza o cabeçalho
        self._marcar_alteracao()  # precisa ser salva

    def remover_logo(self):
        """Remove a logo do cabeçalho e do arquivo de dados ao salvar."""
        self.logo_base64 = None  # apaga a logo
        self.atualizar_logo()  # limpa o cabeçalho
        self._marcar_alteracao()  # precisa ser salva

    # ------------------------------------------------------------------
    # Tema
    # ------------------------------------------------------------------

    def aplicar_tudo(self):
        """Aplica o tema na janela principal e, se estiver aberta, nas configurações."""
        configurar_estilo_global(self, self.tema)  # cores dos widgets ttk
        aplicar_tema_arvore(self, self.tema)  # cores de todos os widgets desta janela
        if self.janela_config is not None:  # também nas configurações, se estiverem abertas
            aplicar_tema_arvore(self.janela_config, self.tema)

    def definir_tema(self, nome):
        """Troca para um tema pronto ou para o personalizado."""
        self.nome_tema = nome  # guarda a escolha
        if nome in TEMAS:  # tema pronto
            self.tema = TEMAS[nome]
        else:  # personalizado usa a cor atual
            self.tema = tema_personalizado(self.cor_personalizada)
        self._marcar_alteracao()  # precisa ser salva
        self.aplicar_tudo()  # reaplica as cores

    def definir_cor_personalizada(self, cor):
        """Recebe a cor da roda a cada movimento e atualiza a interface na hora."""
        self.cor_personalizada = cor  # guarda a cor
        self.nome_tema = "Personalizado"  # o tema passa a ser o personalizado
        self.tema = tema_personalizado(cor)  # gera a paleta
        self._marcar_alteracao()  # precisa ser salva
        self.aplicar_tudo()  # reaplica as cores

    def abrir_configuracoes(self):
        """Abre a janela de configurações, ou traz para frente se já estiver aberta."""
        if self.janela_config is not None:  # já aberta
            self.janela_config.lift()  # traz para frente
            self.janela_config.focus_set()
            return

        janela = JanelaConfiguracoes(self)  # cria a janela
        self.janela_config = janela  # guarda a referência

        def ao_destruir(evento):
            """Limpa a referência quando a janela de configurações é fechada."""
            if evento.widget is janela:  # ignora eventos vindos dos filhos
                self.janela_config = None

        janela.bind("<Destroy>", ao_destruir, add="+")  # soma o evento aos existentes
        self.aplicar_tudo()  # aplica o tema à janela nova

    # ------------------------------------------------------------------
    # Auxiliares
    # ------------------------------------------------------------------

    def mostrar_mensagem(self, texto, erro=False):
        """Mostra uma mensagem na barra inferior, verde para sucesso ou vermelha para erro."""
        self.lbl_mensagem.estado = "erro" if erro else "sucesso"  # guarda o estado para trocas de tema
        self.lbl_mensagem.config(text=texto, fg=self.tema["erro"] if erro else self.tema["sucesso"])  # texto e cor

    def _escrever_lista(self, texto):
        """Substitui o conteúdo da listagem pelo texto informado."""
        self.txt_lista.config(state="normal")  # libera a escrita
        self.txt_lista.delete("1.0", "end")  # apaga o conteúdo antigo
        self.txt_lista.insert("end", texto)  # escreve o novo
        self.txt_lista.config(state="disabled")  # bloqueia a digitação

    def _ler_numero_os(self):
        """Lê o número digitado. Retorna int, ou None se for inválido."""
        texto = self.entry_numero.get().strip()  # texto sem espaços nas pontas
        if not texto.isdigit():  # somente dígitos são aceitos
            self.mostrar_mensagem("Informe um número de OS válido (somente dígitos).", erro=True)
            return None
        return int(texto)  # converte para inteiro

    def _buscar_por_numero(self, numero):
        """Procura a OS com o número informado. Retorna o objeto ou None."""
        for ordem in self.ordens:  # percorre a lista
            if ordem.numero == numero:  # encontrou
                return ordem
        return None  # não existe

    # ------------------------------------------------------------------
    # Funcionalidades
    # ------------------------------------------------------------------

    def cadastrar_os(self):
        """Valida o formulário e cadastra uma nova OS com número automático."""
        dados = {chave: campo.get().strip() for chave, campo in self.campos.items()}  # lê os campos sem espaços nas pontas
        descricao = self.txt_descricao.get("1.0", "end").strip()  # lê o problema

        obrigatorios = {  # campos que não podem ficar vazios
            "Cliente": dados["cliente"],
            "Telefone": dados["telefone"],
            "Equipamento": dados["equipamento"],
            "Marca/modelo": dados["marca_modelo"],
            "Valor": dados["valor"],
            "Problema": descricao,
        }
        vazios = [nome for nome, texto in obrigatorios.items() if not texto]  # nomes dos campos vazios
        if vazios:  # faltou algo
            self.mostrar_mensagem("Preencha os campos: " + ", ".join(vazios) + ".", erro=True)
            return

        try:
            valor = converter_valor(dados["valor"])  # converte o texto em número
        except ValueError as erro:  # valor inválido
            self.mostrar_mensagem(str(erro), erro=True)
            return

        ordem = OrdemServico(  # cria a OS com o próximo número
            numero=self.proximo_numero,
            cliente=dados["cliente"],
            telefone=dados["telefone"],
            equipamento=dados["equipamento"],
            marca_modelo=dados["marca_modelo"],
            descricao=descricao,
            valor=valor,
        )
        self.ordens.append(ordem)  # adiciona à lista
        self.proximo_numero += 1  # avança o contador
        self._marcar_alteracao()  # precisa ser salva

        self.limpar_formulario()  # esvazia o formulário
        self.atualizar_indicadores()  # recalcula números
        self.listar_todas()  # atualiza a listagem
        self.mostrar_mensagem(f"OS {ordem.numero:03d} cadastrada com sucesso!")  # confirma

    def limpar_formulario(self):
        """Esvazia os campos de cadastro sem apagar nenhuma OS."""
        for campo in self.campos.values():  # campos de uma linha
            campo.delete(0, "end")  # apaga o texto
        self.txt_descricao.delete("1.0", "end")  # apaga o campo de várias linhas
        self.mostrar_mensagem("Formulário limpo.")  # informa

    def listar_todas(self):
        """Mostra todas as OS na listagem."""
        self._exibir_ordens(self.ordens)  # usa a lista completa

    def pesquisar(self):
        """Busca por número (se o termo for só dígitos) ou pelo nome do cliente."""
        termo = self.entry_busca.get().strip()  # texto digitado
        if not termo:  # nada digitado
            self.mostrar_mensagem("Informe o nome do cliente ou o número da OS.", erro=True)
            return

        if termo.isdigit():  # número da OS
            resultados = [o for o in self.ordens if o.numero == int(termo)]
        else:  # nome, sem diferenciar maiúsculas
            resultados = [o for o in self.ordens if termo.lower() in o.cliente.lower()]

        if not resultados:  # nada encontrado
            self._escrever_lista("Nenhum resultado encontrado.\n")
            self.mostrar_mensagem(f"Nenhum resultado encontrado para '{termo}'.", erro=True)
            return

        if len(resultados) == 1:  # uma OS: mostra todos os detalhes
            self._escrever_lista(resultados[0].exibir_informacoes())
        else:  # várias: mostra em tabela
            self._exibir_ordens(resultados)
        self.mostrar_mensagem(f"{len(resultados)} OS encontrada(s).")  # quantidade

    def alterar_situacao(self):
        """Muda a situação de uma OS existente."""
        numero = self._ler_numero_os()  # lê e valida o número
        if numero is None:  # inválido
            return

        ordem = self._buscar_por_numero(numero)  # procura a OS
        if ordem is None:  # não existe
            self.mostrar_mensagem(f"OS {numero:03d} não encontrada.", erro=True)
            return

        nova_situacao = self.combo_situacao.get()  # situação escolhida
        if not nova_situacao:  # nenhuma escolhida
            self.mostrar_mensagem("Selecione a nova situação.", erro=True)
            return

        try:
            ordem.alterar_situacao(nova_situacao)  # aplica
        except ValueError as erro:  # situação fora do fluxo
            self.mostrar_mensagem(str(erro), erro=True)
            return

        self._marcar_alteracao()  # precisa ser salva
        self.atualizar_indicadores()  # valores financeiros podem mudar
        self.listar_todas()  # atualiza a tabela
        self.mostrar_mensagem(f"OS {numero:03d} atualizada para '{nova_situacao}'.")  # confirma

    def remover_os(self):
        """Remove uma OS depois de confirmação."""
        numero = self._ler_numero_os()  # lê e valida
        if numero is None:
            return

        ordem = self._buscar_por_numero(numero)  # procura
        if ordem is None:  # não existe
            self.mostrar_mensagem(f"OS {numero:03d} não encontrada.", erro=True)
            return

        confirmado = messagebox.askyesno(  # a remoção não tem desfazer, então pede confirmação
            "Confirmar remoção",
            f"Deseja realmente remover a OS {numero:03d} ({ordem.cliente})?",
            parent=self,
        )
        if not confirmado:  # desistiu
            return

        self.ordens.remove(ordem)  # tira da lista
        self._marcar_alteracao()  # precisa ser salva
        self.atualizar_indicadores()  # recalcula
        self.listar_todas()  # atualiza a tabela
        self.mostrar_mensagem(f"OS {numero:03d} removida com sucesso.")  # confirma

    def substituir_ordens(self, ordens):
        """Troca todos os dados pelos informados (usado pela importação .sgat)."""
        self.ordens = list(ordens)  # cópia da lista recebida
        if self.ordens:  # próximos números não podem repetir os importados
            maior = max(o.numero for o in self.ordens)
            self.proximo_numero = max(self.proximo_numero, maior + 1)
        self._marcar_alteracao()  # precisa ser salva
        self.listar_todas()  # mostra os novos dados
        self.atualizar_indicadores()  # recalcula
        self.mostrar_mensagem(f"{len(self.ordens)} OS importadas. Clique em Salvar alterações.")  # lembra de salvar

    def atualizar_indicadores(self):
        """Recalcula os números dos indicadores a partir da lista atual."""
        def contar(situacao):
            """Conta as OS em uma situação."""
            return sum(1 for o in self.ordens if o.situacao == situacao)

        finalizados = [o for o in self.ordens if o.situacao in (CONCLUIDO, ENTREGUE)]  # concluídas ou entregues
        valores = {  # texto de cada indicador
            "total": str(len(self.ordens)),
            "pendentes": str(contar(PENDENTE)),
            "andamento": str(contar(EM_ANDAMENTO)),
            "concluidos": str(contar(CONCLUIDO)),
            "entregues": str(contar(ENTREGUE)),
            "valor_total": "R$ " + formatar_valor(sum(o.valor for o in self.ordens)),  # soma de todos
            "valor_finalizados": "R$ " + formatar_valor(sum(o.valor for o in finalizados)),  # soma dos finalizados
        }
        for chave, texto in valores.items():  # escreve cada valor
            self.indicadores[chave].config(text=texto)

    def _exibir_ordens(self, ordens):
        """Monta uma tabela de texto com as OS e mostra na listagem."""
        if not ordens:  # nada a mostrar
            self._escrever_lista("Nenhuma ordem de serviço para exibir.\n")
            return

        cabecalho = f"{'OS':<6}{'Cliente':<18}{'Equipamento':<14}{'Situação':<14}{'Valor':>14}"  # títulos alinhados
        linhas = [cabecalho, "-" * len(cabecalho)]  # títulos e separador
        for o in ordens:  # uma linha por OS
            linhas.append(
                f"{o.numero:03d}   "  # número com três dígitos
                f"{o.cliente[:16]:<18}"  # cliente cortado para caber
                f"{o.equipamento[:12]:<14}"  # equipamento cortado para caber
                f"{o.situacao:<14}"  # situação à esquerda
                f"{'R$ ' + formatar_valor(o.valor):>14}"  # valor à direita
            )
        self._escrever_lista("\n".join(linhas) + "\n")  # junta e mostra


if __name__ == "__main__":  # executa só quando o arquivo é rodado diretamente
    acesso = JanelaAcesso()  # primeira tela: criar senha ou fazer login
    if acesso.executar():  # continua somente se o acesso foi liberado
        app = AplicacaoSGAT()  # janela principal
        app.mainloop()  # mantém aberta até fechar
