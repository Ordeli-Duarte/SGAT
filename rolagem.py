"""Área com barras de rolagem para conteúdo que pode sair da tela.

Qualquer parte da interface que possa ficar maior que a janela deve ser
colocada dentro de um AreaRolavel. As barras vertical e horizontal ficam
sempre visíveis; quando o conteúdo cabe, elas simplesmente não se movem.
"""

import tkinter as tk  # widgets básicos (Frame e Canvas)
from tkinter import ttk  # barras de rolagem com aparência moderna

from temas import com_papel  # marca o papel visual dos widgets

_areas = []  # lista das áreas rolláveis abertas, para o evento global saber qual rolar


def _dentro(area, widget):
    """Informa se o widget está dentro da área, subindo pela hierarquia de pais."""
    while widget is not None:  # sobe até a raiz
        if widget is area:  # encontrou a área no caminho
            return True
        widget = getattr(widget, "master", None)  # passa para o pai
    return False


def _rolar_global(evento):
    """Recebe a roda do mouse e rola somente a área que está sob o ponteiro."""
    if getattr(evento, "num", None) == 4:  # roda para cima em alguns Linux
        passos = -1
    elif getattr(evento, "num", None) == 5:  # roda para baixo em alguns Linux
        passos = 1
    else:  # Windows e macOS informam o sentido pelo delta
        passos = -1 if evento.delta > 0 else 1

    for area in list(_areas):  # procura a área que está embaixo do ponteiro
        try:
            alvo = area.winfo_containing(evento.x_root, evento.y_root)  # widget sob o mouse
        except tk.TclError:  # janela já fechada
            continue
        if alvo is None or not _dentro(area, alvo):  # o ponteiro não está nesta área
            continue
        if isinstance(alvo, tk.Text):  # campos de texto têm rolagem própria
            return
        area.rolar(passos)  # rola esta área
        return


class AreaRolavel(tk.Frame):
    """Contêiner com rolagem vertical e horizontal.

    O conteúdo deve ser criado dentro de self.interior. O tamanho do
    interior se ajusta sozinho: ocupa a área disponível e, se for maior,
    as barras permitem ver o restante.
    """

    def __init__(self, pai):
        """Cria o canvas, as barras e o interior que recebe o conteúdo."""
        super().__init__(pai)  # inicializa o Frame que envolve tudo
        com_papel(self, "fundo")  # cor de fundo geral

        self.canvas = tk.Canvas(self, highlightthickness=0, borderwidth=0)  # área visível que recorta o conteúdo
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)  # barra vertical ligada ao canvas
        self.hsb = ttk.Scrollbar(self, orient="horizontal", command=self.canvas.xview)  # barra horizontal ligada ao canvas
        self.canvas.configure(xscrollcommand=self.hsb.set, yscrollcommand=self.vsb.set)  # o canvas avisa as barras quando muda

        self.hsb.pack(side="bottom", fill="x")  # barra horizontal embaixo
        self.vsb.pack(side="right", fill="y")  # barra vertical à direita
        self.canvas.pack(side="left", fill="both", expand=True)  # canvas ocupa o resto

        self.interior = com_papel(tk.Frame(self.canvas), "fundo")  # quadro que contém o conteúdo real
        self.janela_id = self.canvas.create_window(0, 0, window=self.interior, anchor="nw")  # encaixa o interior no canvas

        self.interior.bind("<Configure>", self._ajustar)  # o conteúdo mudou de tamanho
        self.canvas.bind("<Configure>", self._ajustar)  # a área visível mudou de tamanho

        _areas.append(self)  # registra a área para receber a roda do mouse
        self.bind("<Destroy>", self._ao_destruir, add="+")  # remove o registro ao fechar
        for sequencia in ("<MouseWheel>", "<Button-4>", "<Button-5>"):  # roda no Windows/macOS e no Linux
            if not self.bind_all(sequencia):  # liga o evento global uma única vez por aplicação
                self.bind_all(sequencia, _rolar_global)

    def _ajustar(self, _evento=None):
        """Define o tamanho do interior e da área de rolagem.

        O interior nunca fica menor que a área visível, para ocupar o espaço
        todo. Quando o conteúdo pede mais espaço, a área de rolagem cresce.
        """
        largura = max(self.canvas.winfo_width(), self.interior.winfo_reqwidth())  # maior entre a área visível e o pedido do conteúdo
        altura = max(self.canvas.winfo_height(), self.interior.winfo_reqheight())  # idem para a altura
        self.canvas.itemconfigure(self.janela_id, width=largura, height=altura)  # aplica o tamanho ao interior
        self.canvas.configure(scrollregion=(0, 0, largura, altura))  # define até onde a rolagem pode ir

    def rolar(self, passos):
        """Move a visualização verticalmente o número de passos informado."""
        self.canvas.yview_scroll(passos, "units")  # rola pela unidade padrão do canvas

    def _ao_destruir(self, evento):
        """Remove esta área da lista quando ela é destruída."""
        if evento.widget is self and self in _areas:  # ignora eventos vindos dos filhos
            _areas.remove(self)
