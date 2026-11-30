"""Paletas de cores, fontes e aplicação do tema em toda a interface.

Cada tema é um dicionário com as mesmas chaves. Trocar de tema é apenas
trocar qual dicionário está em uso, e todos os widgets se adaptam.

As chaves campo_borda e campo_espessura controlam o contorno dos campos de
digitação. No tema Claro, elas são mais fortes, porque campos brancos sobre
cartões brancos somem.
"""

import colorsys  # conversões entre RGB, HSV e HLS, usadas para gerar paletas
import tkinter as tk  # widgets clássicos do Tkinter
from tkinter import ttk  # widgets com aparência moderna (combobox e barras de rolagem)

FONTE = ("Segoe UI", 10)  # fonte padrão do texto
FONTE_NEGRITO = ("Segoe UI", 10, "bold")  # fonte padrão em destaque
FONTE_SUBTITULO = ("Segoe UI", 12, "bold")  # títulos de cartões
FONTE_TITULO = ("Segoe UI", 16, "bold")  # título principal
FONTE_NUMERO = ("Segoe UI", 17, "bold")  # valores grandes dos indicadores
FONTE_MONO = ("Consolas", 10)  # fonte de largura fixa para tabelas de texto

TEMAS = {  # temas prontos disponíveis no programa
    "Claro": {  # fundo claro com campos de digitação bem marcados
        "fundo": "#F3F5F9",  # cor de fundo geral da janela
        "superficie": "#FFFFFF",  # cor dos cartões e painéis
        "entrada": "#EEF2F7",  # campos de digitação levemente cinza, para se distinguir do cartão branco
        "campo_borda": "#475569",  # contorno escuro dos campos, para ficarem visíveis
        "campo_espessura": 2,  # contorno mais grosso dos campos
        "destaque": "#2563EB",  # cor principal de botões e seleções
        "cabecalho_texto": "#FFFFFF",  # texto sobre a cor de destaque
        "texto": "#1C2430",  # texto principal
        "texto_suave": "#64748B",  # textos de apoio, como rótulos
        "borda": "#D9DFEA",  # linhas e contornos de cartões
        "sucesso": "#15803D",  # mensagens de sucesso
        "erro": "#DC2626",  # mensagens de erro e botões perigosos
    },
    "Escuro": {  # fundo escuro com texto claro
        "fundo": "#0F1419",  # fundo geral
        "superficie": "#181F27",  # cartões
        "entrada": "#222B35",  # campos de digitação
        "campo_borda": "#2C3644",  # contorno dos campos, igual ao contorno comum
        "campo_espessura": 1,  # contorno fino
        "destaque": "#4F8EF7",  # cor principal
        "cabecalho_texto": "#FFFFFF",  # texto sobre o destaque
        "texto": "#E6EAF0",  # texto principal
        "texto_suave": "#8B97A6",  # texto de apoio
        "borda": "#2C3644",  # contornos
        "sucesso": "#4ADE80",  # verde claro
        "erro": "#F87171",  # vermelho claro
    },
}


def hex_para_rgb(cor):
    """Converte uma cor '#RRGGBB' em tupla de três números entre 0 e 1."""
    return tuple(int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5))  # lê cada par de dígitos hexadecimais


def rgb_para_hex(rgb):
    """Converte uma tupla RGB (valores de 0 a 1) em cor '#RRGGBB'."""
    valores = (max(0, min(255, int(round(c * 255)))) for c in rgb)  # limita cada canal entre 0 e 255
    return "#{:02X}{:02X}{:02X}".format(*valores)  # dois dígitos hexadecimais por canal


def misturar(cor_a, cor_b, proporcao):
    """Mistura duas cores: proporção 0 devolve a primeira, 1 devolve a segunda."""
    a = hex_para_rgb(cor_a)  # primeira cor em RGB
    b = hex_para_rgb(cor_b)  # segunda cor em RGB
    misturada = tuple(x * (1 - proporcao) + y * proporcao for x, y in zip(a, b))  # média ponderada de cada canal
    return rgb_para_hex(misturada)  # devolve em hexadecimal


def luminancia(cor):
    """Estima o brilho percebido de uma cor, de 0 (preto) a 1 (branco)."""
    r, g, b = hex_para_rgb(cor)  # separa os canais
    return 0.2126 * r + 0.7152 * g + 0.0722 * b  # pesos que seguem a sensibilidade do olho humano


def tema_personalizado(cor_base):
    """Cria uma paleta completa a partir da cor escolhida na roda.

    A matiz da cor escolhida tinge o fundo, as bordas e os textos de apoio.
    A própria cor vira o destaque dos botões. Cor escura gera interface
    escura; cor clara gera interface clara.
    """
    h, s, _ = colorsys.rgb_to_hsv(*hex_para_rgb(cor_base))  # matiz e saturação da cor escolhida
    sat = min(s, 0.35)  # limita a saturação dos tons de fundo para não ficarem agressivos

    def tom(claridade, saturacao=sat):
        """Gera um tom com a matiz escolhida e a claridade pedida."""
        return rgb_para_hex(colorsys.hls_to_rgb(h, claridade, saturacao))  # HLS para RGB e depois hexadecimal

    cabecalho_texto = "#FFFFFF" if luminancia(cor_base) < 0.6 else "#1C2430"  # branco sobre cor escura, escuro sobre cor clara

    if luminancia(cor_base) < 0.5:  # cor escura: interface escura
        return {
            "fundo": tom(0.11),  # fundo escuro tingido
            "superficie": tom(0.16),  # cartões um pouco mais claros
            "entrada": tom(0.21),  # campos ainda mais claros
            "campo_borda": tom(0.30),  # contorno dos campos
            "campo_espessura": 1,  # contorno fino
            "destaque": cor_base,  # a cor escolhida vira o destaque
            "cabecalho_texto": cabecalho_texto,
            "texto": "#F2F4F7",  # texto claro
            "texto_suave": tom(0.72, 0.12),  # texto de apoio
            "borda": tom(0.30),  # contornos
            "sucesso": "#4ADE80",  # verde claro
            "erro": "#F87171",  # vermelho claro
        }

    return {  # cor clara: interface clara
        "fundo": tom(0.96),  # fundo quase branco tingido
        "superficie": "#FFFFFF",  # cartões brancos
        "entrada": "#FFFFFF",  # campos brancos
        "campo_borda": tom(0.85),  # contorno dos campos, igual ao contorno comum
        "campo_espessura": 1,  # contorno fino
        "destaque": cor_base,  # a cor escolhida vira o destaque
        "cabecalho_texto": cabecalho_texto,
        "texto": "#1C2430",  # texto escuro
        "texto_suave": tom(0.40, 0.15),  # texto de apoio
        "borda": tom(0.85),  # contornos
        "sucesso": "#15803D",  # verde escuro
        "erro": "#DC2626",  # vermelho escuro
    }


def com_papel(widget, papel):
    """Marca o widget com um papel visual (cartao, primario, suave etc.).

    A função de tema lê esse papel para escolher as cores. Retorna o próprio
    widget, o que permite encadear chamadas.
    """
    widget.papel = papel  # guarda o papel como atributo do widget
    return widget


def criar_botao(pai, texto, comando, papel="secundario", largura=14):
    """Cria um botão já com o papel visual informado."""
    botao = tk.Button(pai, text=texto, command=comando, width=largura)  # botão com texto e ação
    return com_papel(botao, papel)  # define o papel e devolve o botão


def configurar_estilo_global(raiz, t):
    """Aplica cores aos widgets ttk e à lista suspensa do combobox.

    Esses widgets são estilizados por estilo, não widget a widget.
    """
    estilo = ttk.Style(raiz)  # gerenciador de estilos da janela
    estilo.theme_use("clam")  # tema base que aceita mudança de cores
    estilo.configure(  # cores do combobox
        "TCombobox",
        fieldbackground=t["entrada"],  # fundo do campo
        background=t["superficie"],  # fundo do botão da seta
        foreground=t["texto"],  # cor do texto
        arrowcolor=t["texto"],  # cor da seta
        bordercolor=t.get("campo_borda", t["borda"]),  # contorno do campo
        lightcolor=t["entrada"],  # luz da borda
        darkcolor=t["entrada"],  # sombra da borda
        selectbackground=t["destaque"],  # fundo do item selecionado
        selectforeground=t["cabecalho_texto"],  # texto do item selecionado
        padding=4,  # espaço interno
    )
    estilo.map(  # cores quando o combobox é somente leitura
        "TCombobox",
        fieldbackground=[("readonly", t["entrada"])],
        foreground=[("readonly", t["texto"])],
        background=[("readonly", t["superficie"])],
    )
    for orientacao in ("Vertical", "Horizontal"):  # as duas barras de rolagem recebem o mesmo visual
        estilo.configure(
            f"{orientacao}.TScrollbar",
            background=t["borda"],  # cor do controle deslizante
            troughcolor=t["fundo"],  # cor da trilha
            bordercolor=t["fundo"],  # contorno
            arrowcolor=t["texto"],  # cor das setas nas pontas
            lightcolor=t["borda"],  # luz
            darkcolor=t["borda"],  # sombra
        )
    raiz.option_add("*TCombobox*Listbox.background", t["entrada"])  # fundo da lista suspensa
    raiz.option_add("*TCombobox*Listbox.foreground", t["texto"])  # texto da lista suspensa
    raiz.option_add("*TCombobox*Listbox.selectBackground", t["destaque"])  # item marcado na lista
    raiz.option_add("*TCombobox*Listbox.selectForeground", t["cabecalho_texto"])  # texto do item marcado


def aplicar_tema_arvore(widget, t):
    """Aplica a paleta ao widget e a todos os seus filhos, em ordem.

    O pai é colorido antes dos filhos, porque os rótulos copiam a cor de
    fundo do pai para não aparecerem como faixas sobre ele.
    """
    _estilizar(widget, t)  # colore o próprio widget
    if hasattr(widget, "aplicar_tema"):  # widgets personalizados podem ter ajustes próprios
        widget.aplicar_tema(t)
    for filho in widget.winfo_children():  # percorre os filhos diretos
        aplicar_tema_arvore(filho, t)  # e, recursivamente, seus descendentes


def _fundo_pai(w):
    """Devolve a cor de fundo do pai, para que o rótulo a acompanhe."""
    return w.master.cget("bg")  # lê a opção bg do contêiner


def _cor_frame(papel, t):
    """Escolhe a cor de fundo de um Frame conforme o seu papel."""
    return {  # mapeia o papel para a chave da paleta
        "cartao": t["superficie"],  # cartão
        "interno": t["superficie"],  # área dentro de um cartão
        "tile": t["fundo"],  # blocos de indicadores e prévias
        "cabecalho": t["destaque"],  # faixa do topo
        "divisor": t["borda"],  # linha separadora
    }.get(papel, t["fundo"])  # os demais papéis usam o fundo geral


def _estilizar(w, t):
    """Aplica as cores certas a um único widget, conforme o tipo e o papel."""
    if isinstance(w, ttk.Widget):  # widgets ttk são tratados em configurar_estilo_global
        return
    papel = getattr(w, "papel", "")  # papel definido por com_papel, ou vazio

    if papel == "amostra":  # quadrado com a cor escolhida na roda
        return  # mantém a própria cor, sem seguir o tema

    if isinstance(w, (tk.Tk, tk.Toplevel)):  # janelas
        w.config(bg=t["fundo"])  # só a cor de fundo

    elif isinstance(w, tk.Frame):  # contêineres
        if papel == "cartao":  # cartões têm contorno fino
            w.config(bg=_cor_frame(papel, t), highlightthickness=1, highlightbackground=t["borda"])
        else:  # os demais não têm contorno
            w.config(bg=_cor_frame(papel, t), highlightthickness=0)

    elif isinstance(w, tk.Label):  # rótulos e textos
        _estilizar_rotulo(w, papel, t)

    elif isinstance(w, tk.Button):  # botões
        _estilizar_botao(w, papel, t)

    elif isinstance(w, (tk.Entry, tk.Text)):  # campos de digitação
        w.config(
            bg=t["entrada"],  # fundo do campo
            fg=t["texto"],  # cor do texto digitado
            insertbackground=t["texto"],  # cor do cursor
            relief="flat",  # sem relevo 3D
            bd=0,  # sem borda nativa
            highlightthickness=t.get("campo_espessura", 1),  # espessura do contorno
            highlightbackground=t.get("campo_borda", t["borda"]),  # contorno quando sem foco
            highlightcolor=t["destaque"],  # contorno quando com foco
            selectbackground=t["destaque"],  # fundo do texto selecionado
            selectforeground=t["cabecalho_texto"],  # texto selecionado
        )

    elif isinstance(w, tk.Radiobutton):  # opções de escolha única
        bg = _fundo_pai(w)  # acompanha o fundo do cartão onde está
        w.config(bg=bg, fg=t["texto"], activebackground=bg, activeforeground=t["texto"],
                 selectcolor=t["entrada"], highlightthickness=0, font=FONTE)

    elif isinstance(w, tk.Scale):  # controle deslizante
        w.config(bg=_fundo_pai(w), fg=t["texto"], troughcolor=t["borda"],
                 activebackground=t["destaque"], highlightthickness=0, bd=0, font=FONTE)

    elif isinstance(w, tk.Canvas):  # áreas de desenho e de rolagem
        w.config(bg=_fundo_pai(w), highlightthickness=0)


def _estilizar_rotulo(w, papel, t):
    """Aplica cor e fonte a um rótulo conforme o papel."""
    if papel == "cabecalho":  # título na faixa de destaque
        w.config(bg=t["destaque"], fg=t["cabecalho_texto"], font=FONTE_TITULO)
    elif papel == "cabecalho_sub":  # subtítulo na faixa de destaque
        w.config(bg=t["destaque"], fg=t["cabecalho_texto"], font=FONTE)
    elif papel == "titulo":  # título de cartão
        w.config(bg=_fundo_pai(w), fg=t["texto"], font=FONTE_SUBTITULO)
    elif papel == "suave":  # texto de apoio
        w.config(bg=_fundo_pai(w), fg=t["texto_suave"], font=FONTE)
    elif papel == "numero":  # valor em destaque dos indicadores
        w.config(bg=_fundo_pai(w), fg=t["destaque"], font=FONTE_NUMERO)
    elif papel == "mensagem":  # barra de mensagens: cor pelo estado
        estado = getattr(w, "estado", "sucesso")  # sucesso ou erro, definido por quem exibe
        w.config(bg=_fundo_pai(w), fg=t[estado], font=FONTE_NEGRITO)
    else:  # rótulo comum
        w.config(bg=_fundo_pai(w), fg=t["texto"], font=FONTE)


def _estilizar_botao(w, papel, t):
    """Aplica cores, fonte e efeito de passagem do mouse a um botão."""
    if papel in ("primario", "ativo"):  # ação principal ou aba selecionada
        bg, fg = t["destaque"], t["cabecalho_texto"]
    elif papel == "perigo":  # ação destrutiva
        bg, fg = t["erro"], "#FFFFFF"
    else:  # botão secundário
        bg, fg = t["superficie"], t["texto"]

    hover = misturar(bg, t["texto"], 0.12)  # cor levemente mais escura para o efeito de passagem
    destaque = papel in ("primario", "ativo", "perigo")  # botões de destaque são sem contorno e em negrito

    w.config(
        bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
        relief="flat", bd=0,
        highlightthickness=0 if destaque else 1,  # secundário ganha contorno fino
        highlightbackground=t["borda"],
        cursor="hand2",  # mãozinha ao passar o mouse
        font=FONTE_NEGRITO if destaque else FONTE,
        padx=12, pady=6,  # espaço interno
    )

    w.cor_normal = bg  # cor normal, restaurada ao sair com o mouse
    w.cor_hover = hover  # cor de passagem do mouse
    if not getattr(w, "_hover_ligado", False):  # liga os eventos apenas uma vez
        w.bind("<Enter>", lambda e, b=w: b.config(bg=b.cor_hover), add="+")  # mouse entra: escurece
        w.bind("<Leave>", lambda e, b=w: b.config(bg=b.cor_normal), add="+")  # mouse sai: volta
        w._hover_ligado = True  # marca como ligado
