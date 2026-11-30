"""Tela de acesso do SGAT.

Na primeira execução, pede a criação da senha de administrador. Nas
seguintes, pede somente o login. Após MAX_TENTATIVAS senhas erradas, o
programa é fechado. O conteúdo fica dentro de uma área rolável, para que
nada fique escondido em janelas pequenas.
"""

import tkinter as tk  # janela e widgets básicos
from tkinter import messagebox  # caixas de aviso e erro

import seguranca  # criação e verificação da senha
from rolagem import AreaRolavel  # área com barras de rolagem
from temas import (  # estilo visual compartilhado
    FONTE,
    FONTE_SUBTITULO,
    FONTE_TITULO,
    TEMAS,
    aplicar_tema_arvore,
    com_papel,
    configurar_estilo_global,
    criar_botao,
)

MAX_TENTATIVAS = 5  # quantas senhas erradas são aceitas antes de fechar
NOME_EMPRESA = "MainTech Informática"  # nome exibido no topo


class JanelaAcesso(tk.Tk):
    """Janela de cadastro ou de login, exibida antes da janela principal."""

    def __init__(self):
        """Monta a tela conforme exista ou não uma senha cadastrada."""
        super().__init__()  # cria a janela raiz
        self.title("Acesso ao SGAT")  # título da janela
        self.geometry("460x500")  # tamanho inicial
        self.minsize(420, 440)  # tamanho mínimo
        self.tema = TEMAS["Claro"]  # tema da tela de acesso
        self.tentativas = 0  # senhas erradas até agora
        self.autenticado = False  # só vira True quando o acesso é liberado
        self.primeiro_acesso = not seguranca.existe_admin()  # True se ainda não há senha
        self.campos = {}  # campos de digitação pelo nome

        self.protocol("WM_DELETE_WINDOW", self.destroy)  # fechar a janela cancela o acesso
        self._montar()  # cria os widgets
        configurar_estilo_global(self, self.tema)  # cores dos widgets ttk
        aplicar_tema_arvore(self, self.tema)  # cores de todos os widgets
        self.bind("<Return>", lambda evento: self._enviar())  # Enter envia o formulário

    def _montar(self):
        """Cria a área rolável e os widgets da tela de acesso."""
        area = AreaRolavel(self)  # contêiner com barras de rolagem
        area.pack(fill="both", expand=True)  # ocupa a janela toda

        cartao = com_papel(tk.Frame(area.interior, padx=28, pady=24), "cartao")  # cartão central
        cartao.pack(padx=18, pady=18)  # centralizado com margens

        com_papel(tk.Label(cartao, text=NOME_EMPRESA.upper(), font=FONTE_TITULO), "titulo").pack(anchor="w")  # nome da empresa
        if self.primeiro_acesso:  # textos diferentes para cada modo
            titulo = "Criar senha de administrador"
            instrucao = "Primeiro acesso. Defina a senha que protegerá o sistema. Ela tem pelo menos 8 caracteres."
            botao = "Criar senha e entrar"
        else:
            titulo = "Entrar no sistema"
            instrucao = "Digite a senha de administrador para continuar."
            botao = "Entrar"

        com_papel(tk.Label(cartao, text=titulo, font=FONTE_SUBTITULO), "titulo").pack(anchor="w", pady=(16, 4))  # título do modo
        com_papel(tk.Label(cartao, text=instrucao, wraplength=360, justify="left"), "suave").pack(anchor="w", pady=(0, 14))  # instrução

        self._campo(cartao, "senha", "Senha")  # campo da senha
        if self.primeiro_acesso:  # no cadastro também pede confirmação
            self._campo(cartao, "confirmar", "Confirmar senha")

        criar_botao(cartao, botao, self._enviar, "primario", 24).pack(anchor="w", pady=(14, 8))  # botão de ação
        self.lbl_msg = com_papel(tk.Label(cartao, text="", anchor="w", wraplength=360, justify="left"), "mensagem")  # área de mensagens
        self.lbl_msg.estado = "erro"  # mensagens desta tela são de erro
        self.lbl_msg.pack(anchor="w")
        self.campos["senha"].focus_set()  # cursor começa no campo da senha

    def _campo(self, pai, chave, rotulo):
        """Cria um rótulo e um campo de senha com os caracteres ocultos."""
        com_papel(tk.Label(pai, text=rotulo, anchor="w"), "suave").pack(anchor="w")  # rótulo acima do campo
        entrada = com_papel(tk.Entry(pai, show="•", width=34, font=FONTE), "entrada")  # campo com bolinhas
        entrada.pack(anchor="w", ipady=4, pady=(2, 10))  # espaço interno e externo
        self.campos[chave] = entrada  # guarda para ler depois

    def _enviar(self):
        """Processa o botão: cria a senha no primeiro acesso ou confere o login."""
        senha = self.campos["senha"].get()  # texto do campo principal
        if self.primeiro_acesso:  # modo de cadastro
            try:
                seguranca.criar_admin(senha, self.campos["confirmar"].get())  # valida e grava
            except ValueError as erro:  # regra não atendida
                self._mostrar_erro(str(erro))
                return
            messagebox.showinfo("Senha criada", "A senha de administrador foi criada. Guarde-a em local seguro.", parent=self)
            self._concluir()  # libera o acesso
            return

        if not senha:  # campo vazio no login
            self._mostrar_erro("Digite a senha.")
            return

        if seguranca.verificar_senha(senha):  # senha correta
            self._concluir()
            return

        self.tentativas += 1  # conta a senha errada
        restantes = MAX_TENTATIVAS - self.tentativas  # quantas ainda são permitidas
        if restantes <= 0:  # acabaram as tentativas
            messagebox.showerror("Acesso bloqueado", "Número máximo de tentativas atingido. O programa será fechado.", parent=self)
            self.destroy()  # encerra sem liberar
            return

        self.campos["senha"].delete(0, "end")  # limpa o campo para nova tentativa
        self._mostrar_erro(f"Senha incorreta. Tentativas restantes: {restantes}.")

    def _concluir(self):
        """Marca o acesso como liberado e fecha esta janela."""
        self.autenticado = True  # sinaliza que o acesso foi concedido
        self.destroy()  # encerra o mainloop desta janela

    def _mostrar_erro(self, texto):
        """Exibe uma mensagem de erro em vermelho abaixo do botão."""
        self.lbl_msg.config(text=texto, fg=self.tema["erro"])  # texto e cor de erro

    def executar(self):
        """Abre a tela, espera o usuário concluir e devolve True se o acesso foi liberado."""
        self.mainloop()  # bloqueia até a janela ser fechada
        return self.autenticado  # resultado do acesso
