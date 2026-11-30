"""Roda de seleção de cor, no estilo dos aplicativos de desenho.

O ângulo em volta do centro define a matiz (a cor em si). A distância do
centro define a saturação (quanto a cor é viva). O controle de brilho
escurece ou clareia a cor escolhida.
"""

import colorsys  # conversões HSV para RGB, usadas para colorir a roda
import math  # funções trigonométricas para ângulos e distâncias
import tkinter as tk  # widgets básicos (Frame, Canvas, Scale, Label)

from temas import FONTE_NEGRITO, com_papel, hex_para_rgb, rgb_para_hex  # helpers de cor e estilo

TAMANHO = 200  # largura e altura da roda, em pixels


class RodaCores(tk.Frame):
    """Seletor de cor com roda, controle de brilho e quadro de pré-visualização."""

    def __init__(self, pai, cor_inicial, ao_mudar):
        """Monta a roda já posicionada na cor inicial.

        ao_mudar é uma função que recebe a nova cor em hexadecimal sempre
        que o usuário altera a seleção.
        """
        super().__init__(pai)  # inicializa o Frame que a roda representa
        com_papel(self, "cartao")  # aparência de cartão, com contorno

        self.ao_mudar = ao_mudar  # função avisada a cada mudança de cor
        self.raio = TAMANHO / 2  # raio da roda, usado em todos os cálculos
        self.h, self.s, self.v = colorsys.rgb_to_hsv(*hex_para_rgb(cor_inicial))  # matiz, saturação e brilho da cor inicial

        corpo = tk.Frame(self)  # contêiner que organiza roda e controles lado a lado
        corpo.pack(padx=14, pady=14)  # espaço em volta do conteúdo

        self.tela = tk.Canvas(corpo, width=TAMANHO, height=TAMANHO, highlightthickness=0, cursor="crosshair")  # área de desenho da roda
        self.tela.grid(row=0, column=0, sticky="n")  # posiciona a roda à esquerda
        self.imagem = self._gerar_roda()  # desenha a roda como imagem
        self.tela.create_image(0, 0, image=self.imagem, anchor="nw")  # coloca a imagem no canto superior esquerdo
        self.sombra = self.tela.create_oval(0, 0, 0, 0, outline="#000000", width=3)  # contorno escuro do marcador, para aparecer em qualquer cor
        self.marcador = self.tela.create_oval(0, 0, 0, 0, outline="#FFFFFF", width=2)  # círculo branco que indica a cor escolhida
        self.tela.bind("<Button-1>", self._ao_tocar)  # clique do mouse seleciona a cor
        self.tela.bind("<B1-Motion>", self._ao_tocar)  # arrastar com o botão pressionado também seleciona

        controles = tk.Frame(corpo)  # contêiner dos controles à direita da roda
        controles.grid(row=0, column=1, sticky="n", padx=(18, 0))  # posiciona à direita com espaço

        tk.Label(controles, text="Brilho", anchor="w", font=FONTE_NEGRITO).pack(anchor="w")  # rótulo do controle de brilho
        self.escala = tk.Scale(controles, from_=0, to=100, orient="horizontal", length=180, showvalue=False)  # barra de brilho de 0 a 100
        self.escala.set(round(self.v * 100))  # posiciona a barra no brilho atual
        self.escala.config(command=self._ao_brilho)  # só liga o evento depois de posicionar, para não disparar à toa
        self.escala.pack(anchor="w", pady=(0, 14))  # posiciona a barra

        self.amostra = com_papel(tk.Frame(controles, width=180, height=64), "amostra")  # quadrado que mostra a cor escolhida
        self.amostra.pack_propagate(False)  # impede que o quadrado encolha para o tamanho do conteúdo
        self.amostra.pack(anchor="w")  # posiciona o quadrado

        self.lbl_hex = tk.Label(controles, text="", font=FONTE_NEGRITO)  # texto com o código hexadecimal
        self.lbl_hex.pack(anchor="w", pady=(10, 0))  # posiciona o código abaixo do quadrado

        self._atualizar(notificar=False)  # pinta o quadrado e o código sem avisar a janela principal

    def _gerar_roda(self):
        """Desenha a roda pixel a pixel, com a matiz, a saturação e brilho máximo.

        Pixels fora do círculo não são pintados, então ficam transparentes.
        """
        n = TAMANHO  # tamanho em pixels
        r = self.raio  # raio em pixels
        imagem = tk.PhotoImage(width=n, height=n)  # imagem vazia (transparente) do tamanho da roda
        for y in range(n):  # percorre as linhas de pixels
            dy = (y + 0.5 - r) / r  # distância vertical do centro, normalizada entre -1 e 1
            xs = [x for x in range(n) if math.hypot((x + 0.5 - r) / r, dy) <= 1]  # colunas que caem dentro do círculo
            if not xs:  # linha fora do círculo: nada a pintar
                continue
            cores = []  # cores de cada pixel desta linha
            for x in xs:  # percorre apenas os pixels dentro do círculo
                dx = (x + 0.5 - r) / r  # distância horizontal do centro, normalizada
                distancia = min(math.hypot(dx, dy), 1)  # saturação: 0 no centro, 1 na borda
                matiz = (math.atan2(dy, dx) / (2 * math.pi)) % 1  # ângulo convertido para matiz entre 0 e 1
                cores.append(rgb_para_hex(colorsys.hsv_to_rgb(matiz, distancia, 1)))  # cor do pixel em hexadecimal
            imagem.put("{" + " ".join(cores) + "}", to=(xs[0], y))  # pinta a linha inteira de uma vez, mais rápido
        return imagem

    def _posicionar_marcador(self):
        """Move o círculo indicador para o ponto correspondente à matiz e saturação atuais."""
        a = self.h * 2 * math.pi  # matiz convertida de volta para ângulo em radianos
        x = self.raio + self.s * self.raio * math.cos(a)  # coordenada horizontal do ponto
        y = self.raio + self.s * self.raio * math.sin(a)  # coordenada vertical do ponto
        for item in (self.sombra, self.marcador):  # os dois círculos ficam na mesma posição
            self.tela.coords(item, x - 7, y - 7, x + 7, y + 7)  # caixa de 14 pixels centrada no ponto

    def _atualizar(self, notificar=True):
        """Recalcula a cor escolhida, atualiza a tela e avisa a janela, se necessário."""
        cor = rgb_para_hex(colorsys.hsv_to_rgb(self.h, self.s, self.v))  # cor final em hexadecimal
        self.amostra.config(bg=cor)  # pinta o quadrado de pré-visualização
        self.lbl_hex.config(text=f"Cor escolhida: {cor}")  # mostra o código da cor
        self._posicionar_marcador()  # move o círculo indicador
        if notificar:  # avisa a janela principal somente quando o usuário mexeu
            self.ao_mudar(cor)

    def _ao_tocar(self, evento):
        """Converte a posição do clique em matiz e saturação e atualiza a cor."""
        r = self.raio  # raio da roda
        dx = (evento.x - r) / r  # posição horizontal do clique, normalizada
        dy = (evento.y - r) / r  # posição vertical do clique, normalizada
        distancia = math.hypot(dx, dy)  # distância do centro
        if distancia > 1:  # clique fora da roda: prende o ponto na borda
            dx /= distancia  # reduz o vetor até o tamanho do raio
            dy /= distancia
            distancia = 1
        self.h = (math.atan2(dy, dx) / (2 * math.pi)) % 1  # ângulo do clique vira matiz
        self.s = distancia  # distância do centro vira saturação
        self._atualizar()  # aplica a nova cor e avisa a janela

    def _ao_brilho(self, valor):
        """Lê a barra de brilho (0 a 100) e atualiza a cor com o novo brilho."""
        self.v = int(float(valor)) / 100  # converte o valor da barra para a faixa de 0 a 1
        self._atualizar()  # aplica a mudança
