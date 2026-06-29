import socket
import threading

class SeegaServer:
    def __init__(self, host='127.0.0.1', port=12345):
        self.host = host
        self.port = port
        self.players = []  # Lista para armazenar conexões dos jogadores
        self.lock = threading.Lock()  # Para evitar conflitos de acesso à lista

    def start_server(self):
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind((self.host, self.port))
        server_sock.listen(2)
        print(f"Servidor Seega iniciado em {self.host}:{self.port}")

        while True:
            conn, addr = server_sock.accept()
            print(f"Novo jogador conectado: {addr}")

            with self.lock:
                self.players.append(conn)

            threading.Thread(target=self.handle_client, args=(conn,), daemon=True).start()

    def handle_client(self, conn):
        try:
            while True:
                data = conn.recv(1024)
                if not data:
                    break

                message = data.decode('utf-8')
                print(f"Recebido: {message}")

                # Repassar a mensagem para o outro jogador
                self.send_to_other(conn, message)

        except Exception as e:
            print(f"Erro com um cliente: {e}")
        finally:
            with self.lock:
                if conn in self.players:
                    self.players.remove(conn)
            conn.close()

    def send_to_other(self, sender_conn, message):
        with self.lock:
            for player in self.players:
                if player != sender_conn:
                    try:
                        player.sendall(message.encode('utf-8'))
                    except Exception as e:
                        print(f"Erro ao enviar para o outro jogador: {e}")

if __name__ == "__main__":
    server = SeegaServer()
    server.start_server()
