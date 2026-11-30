"""Janela de configurações do SGAT.

Seções: Aparência (tema, logo e roda de cores), Segurança (troca de senha),
Sistema (informações) e Dados (exportação e importação). O conteúdo de cada
seção fica numa área rolável, e o botão de salvar fica fixo no rodapé.
"""

import platform  # nome e versão do sistema operacional e do Python
import tkinter as tk  # widgets básicos
from datetime import datetime  # data usada no nome sugerido para exportação
from tkinter import filedialog, messagebox  # janelas de abrir/salvar arquivo e avisos

import exportacao  # formatos de exportação e importação
import persistencia  # nome do arquivo de dados
import seguranca  # troca de senha do administrador
from logo import JanelaRecorte, abrir_imagem, base64_para_foto  # escolha e recorte da logo
from rolagem import AreaRolavel  # área com barras de rolagem
from roda_cores import RodaCores  # roda de cores do tema personalizado
from temas import FONTE, FONTE_SUBTITULO, FONTE_TITULO, com_papel, criar_botao  # estilo compartilhado

VERSAO = "1.0.0"  # versão exibida na seção Sistema
NOME_SISTEMA = "SGAT - Sistema de Gerenciamento de Assistência Técnica"  # nome completo
COPYRIGHT = "© 2026 MainTech Informática. Todos os direitos reservados."  # aviso de direitos
DESENVOLVEDORES = "Equipe de desenvolvimento do SGAT"  # autoria
TEMAS_DISPONIVEIS = ["Claro", "Escuro", "Personalizado"]  # opções do seletor de tema


class JanelaConfiguracoes(tk.Toplevel):
    """Janela secundária com menu lateral, quatro seções roláveis e rodapé de salvamento."""

    SECOES = [  # (chave interna, texto do botão) de cada seção
        ("aparencia", "Aparência"),
        ("seguranca", "Segurança"),
        ("sistema", "Sistema"),
        ("dados", "Dados"),
    ]

    def __init__(self, app):
        """Monta a janela ligada à janela principal (app)."""
        super().__init__(app)  # cria a janela secundária
        self.app = app  # referência à janela principal
        self.title("Configurações")  # título
        self.geometry("800x640")  # tamanho inicial
        self.minsize(640, 520)  # tamanho mínimo
        self.transient(app)  # mantém sobre a janela principal

        cabecalho = com_papel(tk.Frame(self), "cabecalho")  # faixa do topo
        cabecalho.pack(fill="x")  # ocupa a largura
        com_papel(tk.Label(cabecalho, text="Configurações", font=FONTE_TITULO), "cabecalho").pack(anchor="w", padx=22, pady=14)  # título

        rodape = com_papel(tk.Frame(self), "fundo")  # faixa inferior fixa
        rodape.pack(side="bottom", fill="x", padx=16, pady=(0, 16))  # antes do corpo, para ficar embaixo
        self.lbl_status = com_papel(tk.Label(rodape, text="", anchor="w"), "suave")  # texto de status
        self.lbl_status.pack(side="left")  # à esquerda
        criar_botao(rodape, "Salvar alterações", self._salvar, "primario", 20).pack(side="right")  # botão de salvar

        corpo = com_papel(tk.Frame(self), "fundo")  # área entre cabeçalho e rodapé
        corpo.pack(fill="both", expand=True, padx=16, pady=16)  # ocupa o espaço restante

        self.nav = com_papel(tk.Frame(corpo), "fundo")  # coluna do menu lateral
        self.nav.pack(side="left", fill="y", padx=(0, 14))  # à esquerda
        self.botoes_nav = {}  # botões do menu pela chave
        for chave, rotulo in self.SECOES:  # um botão por seção
            botao = criar_botao(self.nav, rotulo, lambda c=chave: self.mostrar(c), "secundario", 14)  # clique troca a seção
            botao.pack(fill="x", pady=4)  # ocupa a largura do menu
            self.botoes_nav[chave] = botao  # guarda para destacar depois

        self.area = AreaRolavel(corpo)  # área rolável onde as seções são desenhadas
        self.area.pack(side="left", fill="both", expand=True)  # ocupa o restante
        self.conteudo = com_papel(self.area.interior, "cartao")  # interior da área, com aparência de cartão

        self.atualizar_status()  # mostra se há alterações
        self.mostrar("aparencia")  # começa pela aparência

    # ------------------------------------------------------------------
    # Salvamento
    # ------------------------------------------------------------------

    def atualizar_status(self):
        """Atualiza o texto do rodapé conforme existam alterações não salvas."""
        if self.app.alteracoes_pendentes:  # há mudanças não gravadas
            self.lbl_status.config(text="Alterações não salvas")
        else:  # tudo gravado
            self.lbl_status.config(text="Todos os dados estão salvos")

    def _salvar(self):
        """Pede à janela principal que grave os dados."""
        self.app.salvar_dados()

    # ------------------------------------------------------------------
    # Navegação entre seções
    # ------------------------------------------------------------------

    def mostrar(self, secao):
        """Desenha a seção pedida e destaca o botão correspondente no menu."""
        for chave, botao in self.botoes_nav.items():  # destaca a seção atual
            botao.papel = "ativo" if chave == secao else "secundario"

        for filho in self.conteudo.winfo_children():  # apaga o conteúdo anterior
            filho.destroy()

        construtores = {  # função que desenha cada seção
            "aparencia": self._secao_aparencia,
            "seguranca": self._secao_seguranca,
            "sistema": self._secao_sistema,
            "dados": self._secao_dados,
        }
        construtores[secao]()  # desenha a seção escolhida
        self.app.aplicar_tudo()  # aplica o tema aos widgets novos

    def _titulo(self, titulo, subtitulo):
        """Cria o título e a descrição no topo de uma seção."""
        com_papel(tk.Label(self.conteudo, text=titulo, font=FONTE_SUBTITULO), "titulo").pack(anchor="w", padx=18, pady=(18, 2))  # título
        com_papel(tk.Label(self.conteudo, text=subtitulo, wraplength=540, justify="left"), "suave").pack(anchor="w", padx=18, pady=(0, 12))  # descrição

    # ------------------------------------------------------------------
    # Aparência
    # ------------------------------------------------------------------

    def _secao_aparencia(self):
        """Desenha os temas, o cartão da logo, a roda (se personalizado) e a prévia."""
        self._titulo("Tema do sistema", "Escolha um tema pronto ou crie uma paleta a partir de uma cor.")

        linha = com_papel(tk.Frame(self.conteudo), "interno")  # linha com os botões de tema
        linha.pack(anchor="w", padx=18)  # alinhada à esquerda
        for nome in TEMAS_DISPONIVEIS:  # um botão por tema
            papel = "primario" if self.app.nome_tema == nome else "secundario"  # destaca o atual
            criar_botao(linha, nome, lambda n=nome: self._escolher_tema(n), papel, 13).pack(side="left", padx=(0, 8))

        self._cartao_logo()  # área de upload e recorte da logo

        if self.app.nome_tema == "Personalizado":  # a roda só aparece no tema personalizado
            roda = RodaCores(self.conteudo, self.app.cor_personalizada, self.app.definir_cor_personalizada)  # roda com a cor atual
            roda.pack(anchor="w", padx=18, pady=(14, 4))  # posiciona
            com_papel(tk.Label(self.conteudo, wraplength=540, justify="left",
                               text="Arraste sobre a roda para escolher a cor. Toda a interface se ajusta em tempo real."),
                      "suave").pack(anchor="w", padx=18)  # explicação

        self._previa()  # exemplo visual do tema

    def _cartao_logo(self):
        """Cria o bloco de logo: pré-visualização e botões para escolher ou remover."""
        cartao = com_papel(tk.Frame(self.conteudo), "tile")  # bloco com fundo próprio
        cartao.pack(anchor="w", fill="x", padx=18, pady=(14, 4))  # ocupa a largura da seção
        com_papel(tk.Label(cartao, text="Logo da empresa", anchor="w"), "titulo").pack(anchor="w", padx=14, pady=(12, 2))  # título
        com_papel(tk.Label(cartao, wraplength=540, justify="left",
                           text="Aparece ao lado do nome, no topo do programa. Aceita qualquer formato de imagem "
                                "(PNG, JPG, GIF, BMP, WEBP e outros). Depois de escolher, arraste o quadrado para "
                                "selecionar a parte que será usada."),
                  "suave").pack(anchor="w", padx=14)  # explicação

        linha = com_papel(tk.Frame(cartao), "tile")  # linha com a prévia e os botões
        linha.pack(anchor="w", padx=14, pady=10)  # posiciona a linha
        foto = base64_para_foto(self.app.logo_base64, 72) if self.app.logo_base64 else None  # miniatura da logo atual
        self._foto_previa = foto  # guarda a referência, senão a imagem some
        tk.Label(linha, image=foto if foto else "", text="" if foto else "Sem logo",  # prévia ou texto de ausência
                 width=10, height=4).pack(side="left")  # tamanho fixo para o bloco não mudar de tamanho
        criar_botao(linha, "Escolher imagem…", self._escolher_logo, "primario", 18).pack(side="left", padx=12)  # abre o seletor
        criar_botao(linha, "Remover logo", self._remover_logo, "perigo", 14).pack(side="left")  # apaga a logo

    def _escolher_logo(self):
        """Pede um arquivo de imagem e abre a janela de recorte."""
        caminho = filedialog.askopenfilename(  # seletor de arquivo
            parent=self,
            title="Escolher imagem para a logo",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff *.ico"),  # formatos comuns
                       ("Todos os arquivos", "*.*")],  # qualquer arquivo; a validação confere se é imagem
        )
        if not caminho:  # cancelou
            return

        try:
            imagem = abrir_imagem(caminho)  # tenta abrir a imagem
        except ValueError as erro:  # não é imagem
            messagebox.showerror("Imagem inválida", str(erro), parent=self)
            return

        JanelaRecorte(self, imagem, self._aplicar_logo, self.app.tema)  # abre o recorte com o tema atual

    def _aplicar_logo(self, recorte):
        """Recebe o recorte escolhido, registra como logo e redesenha a seção."""
        self.app.definir_logo(recorte)  # guarda a logo na aplicação
        self.mostrar("aparencia")  # atualiza a prévia

    def _remover_logo(self):
        """Remove a logo atual e redesenha a seção."""
        self.app.remover_logo()  # apaga a logo na aplicação
        self.mostrar("aparencia")  # atualiza a prévia

    def _previa(self):
        """Mostra um campo e um botão de exemplo com o tema atual."""
        previa = com_papel(tk.Frame(self.conteudo), "tile")  # bloco de exemplo
        previa.pack(anchor="w", fill="x", padx=18, pady=(14, 18))  # ocupa a largura
        com_papel(tk.Label(previa, text="Prévia", anchor="w"), "titulo").pack(anchor="w", padx=14, pady=(12, 6))  # título
        entrada = com_papel(tk.Entry(previa, font=FONTE, width=34), "entrada")  # campo de exemplo
        entrada.insert(0, "Cliente: João Silva")  # texto de exemplo
        entrada.pack(anchor="w", padx=14, ipady=4)  # posiciona o campo
        criar_botao(previa, "Botão de exemplo", lambda: None, "primario", 18).pack(anchor="w", padx=14, pady=12)  # botão sem ação

    def _escolher_tema(self, nome):
        """Troca o tema e redesenha a seção para mostrar ou esconder a roda."""
        self.app.definir_tema(nome)  # aplica o tema
        self.mostrar("aparencia")  # redesenha

    # ------------------------------------------------------------------
    # Segurança
    # ------------------------------------------------------------------

    def _secao_seguranca(self):
        """Desenha os três campos para trocar a senha do administrador."""
        self._titulo("Segurança", "Troque a senha de administrador. É necessário informar a senha atual.")

        self.campos_senha = {}  # campos pelo nome
        for chave, rotulo in [("atual", "Senha atual"), ("nova", "Nova senha"), ("confirmar", "Confirmar nova senha")]:  # ordem do formulário
            linha = com_papel(tk.Frame(self.conteudo), "interno")  # linha com rótulo e campo
            linha.pack(anchor="w", padx=18, pady=4)  # posiciona
            com_papel(tk.Label(linha, text=rotulo, width=20, anchor="w"), "suave").pack(side="left")  # rótulo com largura fixa
            entrada = com_papel(tk.Entry(linha, show="•", width=24, font=FONTE), "entrada")  # campo com caracteres ocultos
            entrada.pack(side="left", ipady=3)  # ao lado do rótulo
            self.campos_senha[chave] = entrada  # guarda para ler depois

        criar_botao(self.conteudo, "Alterar senha", self._alterar_senha, "primario", 18).pack(anchor="w", padx=18, pady=12)  # botão

    def _alterar_senha(self):
        """Valida e grava a nova senha, mostrando o motivo se algo estiver errado."""
        try:
            seguranca.alterar_senha(  # faz as verificações e grava
                self.campos_senha["atual"].get(),
                self.campos_senha["nova"].get(),
                self.campos_senha["confirmar"].get(),
            )
        except ValueError as erro:  # alguma regra não foi atendida
            messagebox.showerror("Senha não alterada", str(erro), parent=self)
            return
        messagebox.showinfo("Senha alterada", "A nova senha de administrador foi salva.", parent=self)  # confirmação
        self.mostrar("seguranca")  # limpa os campos

    # ------------------------------------------------------------------
    # Sistema
    # ------------------------------------------------------------------

    def _secao_sistema(self):
        """Desenha o botão que mostra e esconde as informações do sistema."""
        self._titulo("Sobre o sistema", "Versão instalada e informações do ambiente de execução.")
        self._info_visivel = False  # começa escondido

        criar_botao(self.conteudo, "Mostrar informações do sistema", self._alternar_info, "primario", 28).pack(anchor="w", padx=18)  # botão

        self.area_info = com_papel(tk.Frame(self.conteudo), "interno")  # bloco com as informações
        itens = [  # pares (rótulo, valor)
            ("Sistema", NOME_SISTEMA),
            ("Versão", VERSAO),
            ("Copyright", COPYRIGHT),
            ("Desenvolvido por", DESENVOLVEDORES),
            ("Python", platform.python_version()),  # versão do Python
            ("Tkinter (Tk)", str(tk.TkVersion)),  # versão do Tk
            ("Sistema operacional", f"{platform.system()} {platform.release()}"),  # Windows, Linux etc.
            ("Tema atual", self.app.nome_tema),  # tema em uso
            ("OS cadastradas", str(len(self.app.ordens))),  # quantidade atual
            ("Arquivo de dados", persistencia.ARQUIVO_DADOS.name),  # arquivo salvo
        ]
        for linha, (chave, valor) in enumerate(itens):  # uma linha da grade por item
            tk.Label(self.area_info, text=chave, anchor="w", font=FONTE).grid(row=linha, column=0, sticky="w", padx=(14, 10), pady=4)  # rótulo
            tk.Label(self.area_info, text=valor, anchor="w", justify="left", wraplength=400, font=FONTE).grid(row=linha, column=1, sticky="w", padx=(0, 14), pady=4)  # valor

    def _alternar_info(self):
        """Mostra o bloco de informações se estiver escondido, ou esconde se estiver visível."""
        if self._info_visivel:  # visível: esconde
            self.area_info.pack_forget()
        else:  # escondido: mostra
            self.area_info.pack(anchor="w", fill="x", padx=18, pady=14)
        self._info_visivel = not self._info_visivel  # inverte o estado

    # ------------------------------------------------------------------
    # Dados
    # ------------------------------------------------------------------

    def _secao_dados(self):
        """Desenha as opções de exportação e o botão de importação."""
        self._titulo("Salvamento e exportação",
                     "Os dados são salvos com o botão Salvar alterações (ou Ctrl+S) e carregados automaticamente ao abrir o programa.")

        self.var_formato = tk.StringVar(value="xlsx")  # formato escolhido, começa em Excel
        grupo = com_papel(tk.Frame(self.conteudo), "cartao")  # caixa das opções
        grupo.pack(anchor="w", padx=18, fill="x")
        for chave, (rotulo, _, _) in exportacao.FORMATOS.items():  # uma opção por formato
            com_papel(tk.Radiobutton(grupo, text=rotulo, value=chave, variable=self.var_formato, anchor="w"), "radio").pack(anchor="w", padx=14, pady=4)

        criar_botao(self.conteudo, "Exportar cópia…", self._exportar, "primario", 18).pack(anchor="w", padx=18, pady=(12, 0))  # exportar

        com_papel(tk.Frame(self.conteudo, height=1), "divisor").pack(fill="x", padx=18, pady=16)  # linha separadora

        com_papel(tk.Label(self.conteudo, text="Importar dados", font=FONTE_SUBTITULO), "titulo").pack(anchor="w", padx=18)  # título
        com_papel(tk.Label(self.conteudo, wraplength=540, justify="left",
                           text="Aceita somente arquivos .sgat gerados por este programa. Use para levar os dados para outro computador. Os dados atuais serão substituídos."),
                  "suave").pack(anchor="w", padx=18, pady=(2, 10))  # explicação
        criar_botao(self.conteudo, "Importar arquivo .sgat…", self._importar, "secundario", 24).pack(anchor="w", padx=18)  # importar

    def _exportar(self):
        """Pergunta onde salvar e grava as OS no formato escolhido."""
        if not self.app.ordens:  # nada a exportar
            messagebox.showwarning("Exportar dados", "Não há ordens de serviço para exportar.", parent=self)
            return

        formato = self.var_formato.get()  # formato escolhido
        _, extensao, tipos = exportacao.FORMATOS[formato]  # extensão e filtro
        sugestao = f"ordens_servico_{datetime.now():%Y%m%d_%H%M}{extensao}"  # nome sugerido com data e hora

        caminho = filedialog.asksaveasfilename(  # janela para escolher onde salvar
            parent=self,
            title="Salvar cópia das ordens de serviço",
            initialfile=sugestao,  # nome já preenchido
            defaultextension=extensao,  # adiciona a extensão se faltar
            filetypes=tipos,  # mostra só arquivos desse tipo
        )
        if not caminho:  # cancelou
            return

        try:
            exportacao.exportar(self.app.ordens, caminho, formato)  # grava
        except ImportError as erro:  # biblioteca externa ausente
            messagebox.showerror("Biblioteca necessária", str(erro), parent=self)
            return
        except OSError as erro:  # erro de disco ou permissão
            messagebox.showerror("Erro ao salvar", f"Não foi possível salvar o arquivo.\n\n{erro}", parent=self)
            return

        messagebox.showinfo("Exportação concluída", f"{len(self.app.ordens)} OS exportadas para:\n{caminho}", parent=self)  # confirma

    def _importar(self):
        """Escolhe um arquivo .sgat, valida e substitui os dados após confirmação."""
        caminho = filedialog.askopenfilename(  # janela para escolher o arquivo
            parent=self,
            title="Importar dados do SGAT",
            filetypes=[("Arquivo SGAT", "*.sgat")],  # só arquivos .sgat
        )
        if not caminho:  # cancelou
            return

        try:
            ordens = exportacao.importar_sgat(caminho)  # lê e valida
        except ValueError as erro:  # inválido: mostra o motivo
            messagebox.showerror("Importação não realizada", str(erro), parent=self)
            return

        confirmado = messagebox.askyesno(  # pede confirmação antes de substituir
            "Confirmar importação",
            f"O arquivo contém {len(ordens)} OS.\nOs dados atuais serão substituídos. Deseja continuar?",
            parent=self,
        )
        if not confirmado:  # desistiu
            return

        self.app.substituir_ordens(ordens)  # troca os dados na janela principal
        messagebox.showinfo("Importação concluída", f"{len(ordens)} OS importadas com sucesso.", parent=self)  # confirma
        self.mostrar("dados")  # redesenha
