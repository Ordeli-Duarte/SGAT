"""Logo da empresa.

Abre qualquer formato de imagem (com o Pillow), deixa o usuário escolher a
parte que será usada com uma área quadrada móvel e redimensionável, e
guarda o resultado como texto (base64) dentro do arquivo de dados. Assim a
logo é salva pelo mesmo botão Salvar alterações.
"""

import base64  # converte os bytes da imagem em texto e vice-versa
import io  # memória temporária para gravar a imagem sem criar arquivo
import tkinter as tk  # janela e canvas do recorte

from PIL import Image, ImageOps, ImageTk  # abrir, transformar e exibir imagens

from temas import aplicar_tema_arvore, com_papel, configurar_estilo_global, criar_botao, FONTE

TAMANHO_SALVO = 256  # lado, em pixels, da logo gravada
TAMANHO_CABECALHO = 56  # lado, em pixels, da logo no topo do programa
TAMANHO_MAXIMO_TELA = 560  # maior lado da imagem exibida no recorte
LADO_MINIMO_RECORTE = 40  # menor tamanho permitido para a área de recorte, em pixels da tela
ALCA_CANTO = 12  # área clicável do canto usado para redimensionar


def abrir_imagem(caminho):
    """Abre um arquivo de imagem em qualquer formato suportado pelo Pillow.

    Corrige a rotação de fotos de celular e converte para RGBA, que tem
    transparência. Lança ValueError se o arquivo não for uma imagem válida.
    """
    try:
        imagem = Image.open(caminho)  # abre o arquivo sem carregar tudo ainda
        imagem = ImageOps.exif_transpose(imagem)  # aplica a rotação indicada pela câmera
        return imagem.convert("RGBA")  # carrega a imagem e garante o canal de transparência
    except (OSError, ValueError, Image.DecompressionBombError):  # arquivo ilegível, corrompido ou gigante demais
        raise ValueError("O arquivo selecionado não é uma imagem válida.") from None


def imagem_para_base64(imagem):
    """Reduz a imagem quadrada para o tamanho salvo e devolve o PNG em texto base64."""
    quadrada = imagem.resize((TAMANHO_SALVO, TAMANHO_SALVO), Image.Resampling.LANCZOS)  # redimensiona com boa qualidade
    buffer = io.BytesIO()  # área de memória que recebe o PNG
    quadrada.save(buffer, format="PNG")  # grava o PNG na memória
    return base64.b64encode(buffer.getvalue()).decode("ascii")  # converte os bytes em texto


def base64_para_foto(texto, tamanho):
    """Converte o texto base64 de volta em imagem do Tk, no tamanho pedido.

    Devolve None se não houver logo ou se o texto estiver corrompido.
    """
    if not texto:  # sem logo cadastrada
        return None
    try:
        dados = base64.b64decode(texto)  # volta o texto para bytes
        imagem = Image.open(io.BytesIO(dados)).convert("RGBA")  # abre o PNG da memória
    except (ValueError, OSError):  # texto inválido ou imagem ilegível
        return None
    imagem = imagem.resize((tamanho, tamanho), Image.Resampling.LANCZOS)  # ajusta ao tamanho pedido
    return ImageTk.PhotoImage(imagem)  # converte para o formato que o Tkinter exibe


class JanelaRecorte(tk.Toplevel):
    """Janela com a imagem e um quadrado que o usuário move e redimensiona.

    - Arrastar dentro do quadrado: move a área.
    - Arrastar o canto inferior direito: aumenta ou diminui o quadrado,
      mantendo a proporção de 1:1.
    Ao confirmar, a parte escolhida é recortada da imagem original, em
    resolução total, e entregue para ao_confirmar.
    """

    def __init__(self, pai, imagem, ao_confirmar, tema):
        """Prepara a imagem para exibição e posiciona o quadrado no centro."""
        super().__init__(pai)  # cria a janela secundária
        self.title("Ajustar logo")  # título da janela
        self.transient(pai)  # mantém a janela sobre a principal
        self.resizable(False, False)  # tamanho fixo, para o canvas não ser cortado

        self.imagem = imagem  # imagem original, usada no recorte final
        self.ao_confirmar = ao_confirmar  # função chamada com o recorte
        largura, altura = imagem.size  # tamanho original em pixels
        self.escala = min(TAMANHO_MAXIMO_TELA / largura, TAMANHO_MAXIMO_TELA / altura, 1.0)  # reduz só imagens grandes
        self.dw = max(1, round(largura * self.escala))  # largura exibida
        self.dh = max(1, round(altura * self.escala))  # altura exibida

        reduzida = imagem.resize((self.dw, self.dh), Image.Resampling.LANCZOS)  # versão para exibir
        fundo = Image.new("RGBA", reduzida.size, (255, 255, 255, 255))  # fundo branco para áreas transparentes
        fundo.alpha_composite(reduzida)  # cola a imagem sobre o fundo branco
        self.foto = ImageTk.PhotoImage(fundo.convert("RGB"))  # referência guardada para a imagem não sumir

        instrucao = com_papel(tk.Label(self, text="Arraste o quadrado para escolher a área. Arraste o canto inferior direito para mudar o tamanho.",
                                       wraplength=540, justify="left"), "suave")
        instrucao.pack(padx=16, pady=(14, 6), anchor="w")  # texto explicativo no topo
        self.tela = tk.Canvas(self, width=self.dw, height=self.dh, highlightthickness=0)  # área onde a imagem aparece
        self.tela.pack(padx=16, pady=6)  # posiciona o canvas
        self.tela.create_image(0, 0, image=self.foto, anchor="nw")  # desenha a imagem

        lado = int(min(self.dw, self.dh) * 0.8)  # quadrado inicial ocupa 80% do menor lado
        x0 = (self.dw - lado) // 2  # centraliza horizontalmente
        y0 = (self.dh - lado) // 2  # centraliza verticalmente
        self.box = [x0, y0, x0 + lado, y0 + lado]  # coordenadas do quadrado em pixels da tela

        self.sombra = self.tela.create_rectangle(0, 0, 0, 0, outline="#000000", width=4)  # contorno escuro, visível em qualquer fundo
        self.contorno = self.tela.create_rectangle(0, 0, 0, 0, outline="#FFFFFF", width=2)  # contorno branco do quadrado
        self.alca = self.tela.create_rectangle(0, 0, 0, 0, fill="#FFFFFF", outline="#000000")  # alça do canto para redimensionar
        self._desenhar()  # posiciona as formas

        self.tela.bind("<ButtonPress-1>", self._pressionar)  # clique começa um arraste
        self.tela.bind("<B1-Motion>", self._arrastar)  # movimento com botão pressionado atualiza o quadrado
        self.tela.bind("<ButtonRelease-1>", self._soltar)  # soltar encerra o arraste

        botoes = com_papel(tk.Frame(self), "fundo")  # linha com os botões de ação
        botoes.pack(fill="x", padx=16, pady=(6, 16))  # ocupa a largura da janela
        criar_botao(botoes, "Confirmar", self._confirmar, "primario", 14).pack(side="right")  # confirma o recorte
        criar_botao(botoes, "Cancelar", self.destroy, "secundario", 14).pack(side="right", padx=8)  # fecha sem alterar

        self.modo = None  # "mover", "redimensionar" ou None
        self.inicio = (0, 0)  # ponto onde o arraste começou
        self.box_inicial = list(self.box)  # quadrado no momento em que o arraste começou

        configurar_estilo_global(self, tema)  # cores dos widgets ttk
        aplicar_tema_arvore(self, tema)  # cores de todos os widgets desta janela

    def _desenhar(self):
        """Reposiciona o contorno, a sombra e a alça de acordo com o quadrado atual."""
        x0, y0, x1, y1 = self.box  # coordenadas atuais do quadrado
        for item in (self.sombra, self.contorno):  # contorno e sombra têm a mesma forma
            self.tela.coords(item, x0, y0, x1, y1)
        self.tela.coords(self.alca, x1 - 6, y1 - 6, x1 + 6, y1 + 6)  # alça centrada no canto inferior direito

    def _modo_em(self, x, y):
        """Decide o que o clique vai fazer: redimensionar, mover ou nada."""
        _, _, x1, y1 = self.box  # canto inferior direito do quadrado
        if abs(x - x1) <= ALCA_CANTO and abs(y - y1) <= ALCA_CANTO:  # clique perto do canto
            return "redimensionar"
        if self.box[0] <= x <= x1 and self.box[1] <= y <= y1:  # clique dentro do quadrado
            return "mover"
        return None  # clique fora: não faz nada

    def _pressionar(self, evento):
        """Registra o início do arraste, guardando o quadrado e o ponto do clique."""
        self.modo = self._modo_em(evento.x, evento.y)  # define o modo do arraste
        self.inicio = (evento.x, evento.y)  # ponto inicial
        self.box_inicial = list(self.box)  # quadrado inicial

    def _arrastar(self, evento):
        """Atualiza o quadrado conforme o modo do arraste, sem sair da imagem."""
        if self.modo is None:  # nada foi iniciado sobre o quadrado
            return
        x0, y0, x1, y1 = self.box_inicial  # quadrado no início do arraste
        if self.modo == "mover":  # move pelo mesmo deslocamento do mouse
            dx = evento.x - self.inicio[0]  # quanto andou na horizontal
            dy = evento.y - self.inicio[1]  # quanto andou na vertical
            dx = max(-x0, min(dx, self.dw - x1))  # impede sair pela esquerda ou direita
            dy = max(-y0, min(dy, self.dh - y1))  # impede sair por cima ou por baixo
            self.box = [x0 + dx, y0 + dy, x1 + dx, y1 + dy]  # novo quadrado
        elif self.modo == "redimensionar":  # o canto acompanha o mouse, mantendo o quadrado
            lado = max(evento.x - x0, evento.y - y0, LADO_MINIMO_RECORTE)  # maior lado entre os dois eixos
            lado = min(lado, self.dw - x0, self.dh - y0)  # não passa da borda da imagem
            self.box = [x0, y0, x0 + lado, y0 + lado]  # quadrado com o novo tamanho
        self._desenhar()  # redesenha as formas

    def _soltar(self, _evento):
        """Encerra o arraste."""
        self.modo = None  # nenhum modo ativo

    def _confirmar(self):
        """Recorta a parte escolhida da imagem original e entrega ao chamador."""
        x0, y0, x1, y1 = self.box  # quadrado na tela
        ox = round(x0 / self.escala)  # coluna inicial na imagem original
        oy = round(y0 / self.escala)  # linha inicial na imagem original
        lado = round((x1 - x0) / self.escala)  # lado na imagem original
        largura, altura = self.imagem.size  # tamanho da imagem original
        lado = max(1, min(lado, largura - ox, altura - oy))  # garante que o recorte cabe na imagem
        recorte = self.imagem.crop((ox, oy, ox + lado, oy + lado))  # recorte quadrado em resolução total
        self.destroy()  # fecha a janela de recorte
        self.ao_confirmar(recorte)  # entrega o recorte a quem pediu
