import tkinter as tk
from tkinter import messagebox, simpledialog
import socket
import threading


# Funcionalidades Básicas
# Controle de turno, com definição de quem inicia a partida
# Movimentação das peças nos tabuleiros
# Desistência
# Chat para comunicação durante toda a partida
# Indicação de vencedor

class SeegaGame:
    def __init__(self, janela):
        self.janela = janela
        self.janela.title("Jogo - Seega")
        self.janela.resizable(True, True)  # Desabilita redimencionamento horizontal e vertical
        self.janela.configure(bg="#64a1ad")  # Cor de fundo com tema areia

        # Constantes
        self.TAMANHO_TABULEIRO = 5  # 5x5
        self.TAMANHO_CELULA = 80
        self.RAIO_PECA = 30

        # Cores
        self.COR_TABULEIRO = "#64a1ad"  # bege
        self.COR_LINHA = "#8B4513"  # marrom
        self.COR = {
            0: "#D2B48C",  # vazio - cor do tabuleiro
            1: "#000000",  # Jogador 1- preto
            2: "#FFFFFF"  # Jogador 2 - branco
        }

        # Estado do jogo
        self.fase = "setup"  #  setup, play
        self.meu_numero_jogador = None  # Número do jogador local (1 ou 2)
        self.jogador_atual = 1  # Jogador atual (1 ou 2)
        self.contagem_pecas = {1: 0, 2: 0}  # Contagem de peças colocadas
        self.max_pecas = 12  # Cada jogador tem 12 peças
        self.peca_selecionada = None  # Peça selecionada para movimento
        self.ultimo_movimento = None  # Último movimento realizado
        self.captura = {1: 0, 2: 0}  # Peças capturadas
        self.processando_movimento_remoto = False  # Flag para controlar processamento de movimentos remotos
        self.receiver_restart = False
        self.fim_jogo = False  # Flag para indicar se o jogo acabou

        # Criar tabuleiro 5x5 (0 = vazio, 1 = jogador 1, 2 = jogador 2)
        # O centro do tabuleiro é usado como "citadela" na fase de configuração
        self.board = [[0 for _ in range(self.TAMANHO_TABULEIRO)] for _ in range(self.TAMANHO_TABULEIRO)]
        self.board[2][2] = -1  # Citadela (centro do tabuleiro)

        # Frame para o tabuleiro - vou deixar o tabuleiro da mesma cor de fundo do que da janela
        self.main_frame = tk.Frame(janela, bg=self.COR_TABULEIRO)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        self.board_frame = tk.Frame(self.main_frame, bg=self.COR_TABULEIRO, padx=20, pady=20)
        self.board_frame.pack(side=tk.LEFT, pady=10) # Fica melhor a esquerda que no topo

        # Canvas para desenhar o tabuleiro
        self.canvas = tk.Canvas(
            self.board_frame,
            width=self.TAMANHO_CELULA * self.TAMANHO_TABULEIRO,
            height=self.TAMANHO_CELULA * self.TAMANHO_TABULEIRO,
            bg=self.COR_TABULEIRO,
            highlightthickness=2,
            highlightbackground=self.COR_LINHA
        )
        self.canvas.pack()

        # Frame para as informações
        self.info_frame = tk.Frame(janela, bg="#64a1ad", padx=10, pady=10)
        self.info_frame.pack(fill=tk.X)

        # Informações do jogo
        self.player_label = tk.Label(
            self.info_frame,
            text=f"Jogador atual: {self.jogador_atual}",
            font=("Arial", 14, "bold"),
            bg="#64a1ad",
            fg=self.COR[self.jogador_atual]
        )
        self.player_label.pack(side=tk.LEFT, padx=20)

        self.fase_label = tk.Label(
            self.info_frame,
            text=f"fase: {self.fase.upper()}", # Vou deixar o rótulo do status da fase em maiúsculo
            font=("Arial", 14, "bold"),
            bg="#64a1ad"
        )
        self.fase_label.pack(side=tk.RIGHT, padx=20)

        # Frame para contagem de peças
        self.counter_frame = tk.Frame(janela, bg="#64a1ad", padx=10, pady=10)
        self.counter_frame.pack(fill=tk.X)

        # Contadores de peças
        self.p1_counter = tk.Label(
            self.counter_frame,
            text=f"Jogador 1: {self.contagem_pecas[1]}/{self.max_pecas} peças",
            font=("Arial", 10),
            bg="#64a1ad"
        )
        self.p1_counter.pack(side=tk.LEFT, padx=20)

        self.p2_counter = tk.Label(
            self.counter_frame,
            text=f"Jogador 2: {self.contagem_pecas[2]}/{self.max_pecas} peças",
            font=("Arial", 10),
            bg="#64a1ad"
        )
        self.p2_counter.pack(side=tk.RIGHT, padx=20)

        # Frame para os botões
        self.button_frame = tk.Frame(janela, bg="#64a1ad")  # Cor opcional
        self.button_frame.pack(pady=10)

        # Botão de desistir
        self.surrender_button = tk.Button(
            self.button_frame,
            text="Desistir",
            font=("Arial", 12),
            bg="#a20929",
            fg="white",
            command=self.surrender_game
        )
        self.surrender_button.pack(side=tk.LEFT, padx=10)

        # Botão de reiniciar
        self.restart_button = tk.Button(
            self.button_frame,
            text="Reiniciar",
            font=("Arial", 12),
            bg="#0d8218",
            fg="white",
            command=self.send_restart
        )
        self.restart_button.pack(side=tk.LEFT, pady=10)

        # Vinculando o clique do mouse ao tabuleiro
        self.canvas.bind("<Button-1>", self.handle_click)

        # Inicializar o tabuleiro
        self.draw_board()
        self.update_display()

        self.create_chat_interface()
        self.setup_network()

        # Depois de conectar ao servidor, escolher o jogador que começa
        self.janela.after(1000, self.choose_starting_player)

    def draw_board(self):
        # Desenhar o tabuleiro 5x5
        for row in range(self.TAMANHO_TABULEIRO):
            for col in range(self.TAMANHO_TABULEIRO):
                # Calcular as coordenadas
                x1 = col * self.TAMANHO_CELULA
                y1 = row * self.TAMANHO_CELULA
                x2 = x1 + self.TAMANHO_CELULA
                y2 = y1 + self.TAMANHO_CELULA

                # Desenhar a célula
                if row == 2 and col == 2:  # Centro (citadela)
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill="#B8860B", outline=self.COR_LINHA)
                else:
                    self.canvas.create_rectangle(x1, y1, x2, y2, fill=self.COR_TABULEIRO, outline=self.COR_LINHA)

    def draw_pieces(self):
        # Limpar as peças anteriores
        self.canvas.delete("piece")

        # Desenhar as peças no tabuleiro
        for row in range(self.TAMANHO_TABULEIRO):
            for col in range(self.TAMANHO_TABULEIRO):
                # Calcular o centro da célula
                x = col * self.TAMANHO_CELULA + self.TAMANHO_CELULA // 2
                y = row * self.TAMANHO_CELULA + self.TAMANHO_CELULA // 2

                # Desenhar a peça se existir
                if self.board[row][col] > 0:
                    player = self.board[row][col]
                    color = self.COR[player]
                    outline_color = "#000000" if player == 2 else "#FFFFFF"

                    # Destacar a peça selecionada
                    width = 3 if (row, col) == self.peca_selecionada else 1

                    self.canvas.create_oval(
                        x - self.RAIO_PECA, y - self.RAIO_PECA,
                        x + self.RAIO_PECA, y + self.RAIO_PECA,
                        fill=color, outline=outline_color, width=width, tags="piece"
                    )

    def update_display(self):
        # Atualizar exibição das peças
        self.draw_pieces()

        # Atualizar os rótulos de informação
        self.player_label.config(
            text=f"Jogador atual: {self.jogador_atual}",
            fg=self.COR[self.jogador_atual]
        )

        self.fase_label.config(text=f"fase: {self.fase.upper()}")

        self.p1_counter.config(
            text=f"Jogador 1 (Preto): {self.contagem_pecas[1]}/{self.max_pecas} peças - Capturadas: {self.captura[1]}"
        )

        self.p2_counter.config(
            text=f"Jogador 2 (Branco): {self.contagem_pecas[2]}/{self.max_pecas} peças - Capturadas: {self.captura[2]}"
        )

        # Informar qual é o jogador local
        if self.meu_numero_jogador:
            cor_jogador = "Preto" if self.meu_numero_jogador == 1 else "Branco"
            self.janela.title(f"Jogo Seega - Você é o Jogador {self.meu_numero_jogador} ({cor_jogador})")

    def choose_starting_player(self):
        """Solicita ao usuário quem deve começar o jogo"""
        try:
            # Perguntar quem será o jogador local
            player_choice = simpledialog.askinteger("Escolha do Jogador",
                                                    "Qual jogador você quer ser?\n1 - Preto\n2 - Branco",
                                                    minvalue=1, maxvalue=2)

            if player_choice:
                self.meu_numero_jogador = player_choice

                # Perguntar quem deve começar
                starter = simpledialog.askinteger("Quem Começa",
                                                  "Quem deve começar o jogo?\n1 - Jogador Preto\n2 - Jogador Branco",
                                                  minvalue=1, maxvalue=2)

                if starter:
                    self.jogador_atual = starter
                    # Enviar informação para o outro jogador
                    self.sock.sendall(f"START:{starter},{self.meu_numero_jogador}".encode('utf-8'))
                    self.update_display()
                    messagebox.showinfo("Jogo Iniciado", f"O Jogador {starter} começará o jogo.")
        except Exception as e:
            self.display_message(f"Erro ao configurar o jogo: {e}")

    def handle_click(self, event):
        # Ignorar cliques se o jogo acabou
        if self.fim_jogo:
            return

        # Converter as coordenadas do clique em índices de linha e coluna
        col = event.x // self.TAMANHO_CELULA
        row = event.y // self.TAMANHO_CELULA

        # Verificar se está dentro dos limites do tabuleiro
        if 0 <= row < self.TAMANHO_TABULEIRO and 0 <= col < self.TAMANHO_TABULEIRO:
            # Verificar se é a vez do jogador local
            if self.meu_numero_jogador == self.jogador_atual:
                # Processar o movimento localmente
                result = self.processa_movimento(row, col)

                # Enviar o movimento ao servidor apenas se foi bem-sucedido
                if result:
                    move = f"{row},{col}"
                    try:
                        self.sock.sendall(f"MOVE:{move}".encode('utf-8'))
                    except Exception as e:
                        self.display_message(f"Erro ao enviar movimento: {e}")
            else:
                messagebox.showinfo("Não é sua vez", "Aguarde a sua vez para jogar.")

    def processa_movimento(self, row, col):
        # Função unificada para processar movimentos, seja local ou remoto
        if self.fase == "setup":
            return self.handle_setup_fase(row, col)
        else:  # fase de jogo
            return self.handle_play_fase(row, col)

    def handle_setup_fase(self, row, col):
        # Verificar se a célula está vazia e não é a citadela
        if self.board[row][col] == 0 and not (row == 2 and col == 2):
            # Colocar a peça do jogador atual
            self.board[row][col] = self.jogador_atual
            self.contagem_pecas[self.jogador_atual] += 1

            # Alternar para o próximo jogador
            self.jogador_atual = 3 - self.jogador_atual  # Alternar entre 1 e 2

            # Verificar se é hora de mudar para a fase de jogo
            if self.contagem_pecas[1] == self.max_pecas and self.contagem_pecas[2] == self.max_pecas:
                self.fase = "play"
                # Limpar a marcação da citadela
                self.board[2][2] = 0
                self.janela.after(10, lambda: messagebox.showinfo("fase de Jogo",
                                                                  "Começando a fase de jogo! Mova suas peças e capture as do oponente."))

            # Atualizar a exibição
            self.update_display()
            return True

        return False

    def handle_play_fase(self, row, col):
        # Se nenhuma peça estiver selecionada
        if self.peca_selecionada is None:
            # Verificar se a célula contém uma peça do jogador atual
            if self.board[row][col] == self.jogador_atual:
                self.peca_selecionada = (row, col)
                self.update_display()
                return True
        else:
            # Se já tiver uma peça selecionada, tentar mover
            result = self.try_move(self.peca_selecionada[0], self.peca_selecionada[1], row, col)
            # Limpar a seleção após a tentativa de movimento
            self.peca_selecionada = None
            self.update_display()
            return result

        return False

    def try_move(self, from_row, from_col, to_row, to_col):
        # Verificar se o movimento é válido
        if self.is_valid_move(from_row, from_col, to_row, to_col):
            # Realizar o movimento
            self.board[to_row][to_col] = self.board[from_row][from_col]
            self.board[from_row][from_col] = 0
            self.ultimo_movimento = (to_row, to_col)

            # Verificar capturas
            capturas_realizadas = self.check_captures(to_row, to_col)

            # Verificar condições de vitória
            if self.check_win_condition():
                return True

            # Alternar para o próximo jogador
            self.jogador_atual = 3 - self.jogador_atual
            self.update_display()  # Atualizar a interface após trocar de jogador

            # Verificar se o jogador atual pode se mover
            if not self.can_player_move():
                # Se o jogador atual não pode se mover, verificar se o outro jogador pode
                jogador_atual_temp = self.jogador_atual
                self.jogador_atual = 3 - self.jogador_atual
                if not self.can_player_move():
                    # Se nenhum jogador pode se mover, é empate
                    self.fim_jogo = True
                    self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                                      "Empate! Nenhum dos jogadores pode se mover."))
                else:
                    # Se apenas o jogador atual não pode se mover, o outro vence
                    self.fim_jogo = True
                    self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                                      f"Jogador {3 - jogador_atual_temp} venceu! Jogador {jogador_atual_temp} não pode se mover."))
                # Restaurar o jogador atual
                self.jogador_atual = jogador_atual_temp
                return True

            return True

        return False

    def is_valid_move(self, from_row, from_col, to_row, to_col):
        # Verificar se o destino está vazio
        if self.board[to_row][to_col] != 0:
            return False

        # Verificar se o movimento não é diagonal
        if from_row != to_row and from_col != to_col:
            return False

        # Verificar se é apenas uma casa de distância
        if abs(from_row - to_row) + abs(from_col - to_col) != 1:
            return False

        return True

    def check_captures(self, row, col):
        opponent = 3 - self.jogador_atual
        directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # Direita, Baixo, Esquerda, Cima
        capturas = 0

        for dr, dc in directions:
            # Verificar se há peça do oponente na direção
            r1, c1 = row + dr, col + dc
            if self.is_valid_position(r1, c1) and self.board[r1][c1] == opponent:
                # Verificar se há peça do jogador atual no outro lado
                r2, c2 = r1 + dr, c1 + dc
                if self.is_valid_position(r2, c2) and self.board[r2][c2] == self.jogador_atual:
                    # Capturar a peça
                    self.board[r1][c1] = 0
                    self.captura[self.jogador_atual] += 1
                    capturas += 1

        return capturas

    def is_valid_position(self, row, col):
        return 0 <= row < self.TAMANHO_TABULEIRO and 0 <= col < self.TAMANHO_TABULEIRO

    def can_player_move(self):
        # Verificar se o jogador atual pode mover alguma peça
        for row in range(self.TAMANHO_TABULEIRO):
            for col in range(self.TAMANHO_TABULEIRO):
                if self.board[row][col] == self.jogador_atual:
                    # Verificar movimentos possíveis
                    directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # Direita, Baixo, Esquerda, Cima
                    for dr, dc in directions:
                        r, c = row + dr, col + dc
                        if self.is_valid_position(r, c) and self.board[r][c] == 0:
                            return True
        return False

    def check_win_condition(self):
        # Verificar se algum jogador tem menos de 2 peças
        pieces_player1 = self.contagem_pecas[1] - self.captura[2]
        pieces_player2 = self.contagem_pecas[2] - self.captura[1]

        if pieces_player1 < 2:
            self.fim_jogo = True
            self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                              "Jogador 2 venceu! Jogador 1 tem menos de 2 peças."))
            return True

        if pieces_player2 < 2:
            self.fim_jogo = True
            self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                              "Jogador 1 venceu! Jogador 2 tem menos de 2 peças."))
            return True

        # Verifique o número de peças restantes no tabuleiro para cada jogador
        count_player1 = sum(row.count(1) for row in self.board)
        count_player2 = sum(row.count(2) for row in self.board)

        if count_player1 < 2:
            self.fim_jogo = True
            self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                              "Jogador 2 venceu! Jogador 1 tem menos de 2 peças no tabuleiro."))
            return True

        if count_player2 < 2:
            self.fim_jogo = True
            self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                              "Jogador 1 venceu! Jogador 2 tem menos de 2 peças no tabuleiro."))
            return True

        # ADICIONAR ESTA VERIFICAÇÃO DE EMPATE
        # Verificar se há empate (nenhum dos jogadores pode se mover)
        jogador_atual_original = self.jogador_atual

        # Verificar se o jogador atual pode se mover
        pode_mover_atual = self.can_player_move()

        # Trocar temporariamente o jogador para verificar se o outro também pode se mover
        self.jogador_atual = 3 - self.jogador_atual
        pode_mover_outro = self.can_player_move()

        # Restaurar o jogador atual
        self.jogador_atual = jogador_atual_original

        # Se nenhum dos jogadores pode se mover, é empate
        if not pode_mover_atual and not pode_mover_outro:
            self.fim_jogo = True
            self.janela.after(10, lambda: messagebox.showinfo("Fim de Jogo",
                                                              "Empate! Nenhum dos jogadores pode se mover."))
            return True

        return False

    def surrender_game(self):
        # Confirmação antes de desistir
        if messagebox.askyesno("Desistir", "Tem certeza que deseja desistir? Isso dará a vitória ao adversário."):
            # Determinar o vencedor (o adversário do jogador local)
            winner = 3 - self.meu_numero_jogador
            cor_vencedor = "Preto" if winner == 1 else "Branco"

            # Exibir mensagem de vitória para o adversário
            messagebox.showinfo("Fim de Jogo", f"Jogador {winner} ({cor_vencedor}) venceu por desistência!")

            # Enviar mensagem de desistência ao servidor
            try:
                self.sock.sendall(f"SURRENDER:{self.meu_numero_jogador}".encode('utf-8'))
            except Exception as e:
                self.display_message(f"Erro ao enviar desistência: {e}")

            # Reiniciar o jogo sem fechar a janela
            self.reset_game_state()

    def reset_game_state(self):
        # Reiniciar as variáveis do jogo
        self.fase = "setup"
        self.jogador_atual = 1  # Valor padrão, será atualizado após a escolha
        self.contagem_pecas = {1: 0, 2: 0}
        self.peca_selecionada = None
        self.ultimo_movimento = None
        self.captura = {1: 0, 2: 0}
        self.fim_jogo = False

        # Limpar o tabuleiro
        self.board = [[0 for _ in range(self.TAMANHO_TABULEIRO)] for _ in range(self.TAMANHO_TABULEIRO)]
        self.board[2][2] = -1  # Citadela (centro do tabuleiro)

        # Atualizar a exibição
        self.update_display()

        # Escolher quem começa novamente
        self.janela.after(500, self.choose_starting_player)
    def setup_network(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        HOST = '127.0.0.1'
        PORT = 12345

        try:
            self.sock.connect((HOST, PORT))
            threading.Thread(target=self.receive_messages, daemon=True).start()
            self.display_message("Conectado ao servidor com sucesso!")
        except Exception as e:
            self.display_message(f"Não foi possível conectar ao servidor: {e}")
            messagebox.showerror("Erro de Conexão", f"Não foi possível conectar ao servidor: {e}")

    def create_chat_interface(self):
        self.chat_frame = tk.Frame(self.main_frame, bg="#F5DEB3", width=250)
        self.chat_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

        self.chat_log = tk.Text(self.chat_frame, height=20, width=30, state=tk.DISABLED, bg="#ffffff")
        self.chat_log.pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        self.entry_frame = tk.Frame(self.chat_frame, bg="#F5DEB3")
        self.entry_frame.pack(side=tk.BOTTOM, fill=tk.X)

        self.chat_entry = tk.Entry(self.entry_frame, width=25)
        self.chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5, pady=5)
        self.chat_entry.bind("<Return>", lambda event: self.send_message())

        self.send_button = tk.Button(self.entry_frame, text="Enviar", command=self.send_message, bg="#606160",
                                     fg="white")
        self.send_button.pack(side=tk.RIGHT, padx=5)

    def send_message(self):
        msg = self.chat_entry.get().strip()
        if msg:
            try:
                self.sock.sendall(f"CHAT:{msg}".encode('utf-8'))
                self.display_message(f"Você: {msg}")
            except Exception as e:
                self.display_message(f"Erro ao enviar mensagem: {e}")
            self.chat_entry.delete(0, tk.END)

    def receive_messages(self):
        while True:
            try:
                data = self.sock.recv(1024)
                if not data:
                    break
                message = data.decode('utf-8')

                # Usar after para processar mensagens na thread principal
                self.janela.after(0, self.process_received_message, message)
            except Exception as e:
                print(f"Erro ao receber mensagem: {e}")
                self.janela.after(0, self.display_message, f"Erro na conexão: {e}")
                break

    #Flag para evitar loop ao reniciar jogo
    def send_restart(self):
        if not self.receiver_restart:
            self.sock.sendall("RESTART".encode('utf-8'))
        self.reset_game_state()

    def process_received_message(self, message):
        if message.startswith("CHAT:"):
            chat_text = message[5:]  # Remove o "CHAT:"
            self.display_message(f"Outro jogador: {chat_text}")
        elif message.startswith("MOVE:"):
            move_text = message[5:]  # Remove o "MOVE:"
            try:
                row, col = map(int, move_text.split(','))
                self.handle_received_move(row, col)
            except Exception as e:
                self.display_message(f"Erro ao processar movimento: {e}")
        elif message == "RESTART":
            self.receiver_restart = True
            self.reset_game_state()
            self.receiver_restart = False

        elif message.startswith("SURRENDER:"):
            # Processa a desistência do oponente
            try:
                player_number = int(message.split(':')[1])
                winner = 3 - player_number  # Determina o vencedor
                cor_vencedor = "Preto" if winner == 1 else "Branco"

                # Exibir mensagem de vitória
                messagebox.showinfo("Fim de Jogo",
                                    f"Jogador {winner} ({cor_vencedor}) venceu por desistência do oponente!")

                # Reiniciar o jogo
                self.receiver_restart = True
                self.reset_game_state()
                self.receiver_restart = False
            except Exception as e:
                self.display_message(f"Erro ao processar desistência: {e}")
        elif message.startswith("START:"):
            # Processa informações de início de jogo
            try:
                start_info = message[6:].split(',')  # Remove o "START:"
                starter = int(start_info[0])
                outro_jogador = int(start_info[1])

                # Configure o jogador local como o oposto do outro jogador
                self.meu_numero_jogador = 3 - outro_jogador  # Se outro jogador é 1, então eu sou 2, e vice-versa

                # Configure quem começa
                self.jogador_atual = starter

                self.update_display()
                messagebox.showinfo("Jogo Iniciado", f"O Jogador {starter} começará o jogo.")

            except Exception as e:
                self.display_message(f"Erro ao processar informações de início: {e}")

    def handle_received_move(self, row, col):
        # Sinaliza que estamos processando um movimento remoto
        self.processando_movimento_remoto = True

        # Processa o movimento
        self.processa_movimento(row, col)

        # Restaura a flag
        self.processando_movimento_remoto = False

        # Atualiza a interface
        self.update_display()

    def display_message(self, message):
        def update_chat():
            self.chat_log.config(state=tk.NORMAL)
            self.chat_log.insert(tk.END, message + "\n")
            self.chat_log.config(state=tk.DISABLED)
            self.chat_log.see(tk.END)

        # Garantir que a atualização da interface aconteça na thread principal
        if threading.current_thread() is not threading.main_thread():
            self.janela.after(0, update_chat)
        else:
            update_chat()


# Iniciar a aplicação
if __name__ == "__main__":
    root = tk.Tk()
    game = SeegaGame(root)
    root.mainloop()