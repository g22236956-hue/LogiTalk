import socket
import threading

HOST = '0.0.0.0'
PORT = 8080

clients = {}  # {socket: username}
lock = threading.Lock()


def broadcast(data, exclude_socket=None):
    """Рассылает сообщение всем клиентам, кроме отправителя."""
    with lock:
        for client in list(clients.keys()):
            if client != exclude_socket:
                try:
                    client.sendall(data)
                except:
                    # Если клиент отключился — удалить его
                    try:
                        username = clients.pop(client)
                        print(f"{username} відключився (broadcast error)")
                        broadcast(f"LEAVE@{username}\n".encode())
                        client.close()
                    except:
                        pass


def send_private(sender, target, message):
    """Отправка личного сообщения."""
    with lock:
        for sock, user in clients.items():
            if user == target:
                try:
                    sock.sendall(f"PRIVATE@{sender}@{target}@{message}\n".encode())
                    return
                except:
                    pass


def handle_command(author, message, client_socket):
    """Обработка команд, начинающихся с '/'."""
    cmd = message.split()

    if cmd[0] == "/list":
        users = ", ".join(clients.values())
        client_socket.sendall(f"SYSTEM@Список користувачів: {users}\n".encode())

    elif cmd[0] == "/kick" and len(cmd) > 1:
        target = cmd[1]
        with lock:
            for sock, user in list(clients.items()):
                if user == target:
                    try:
                        sock.sendall("SYSTEM@Вас вигнано адміністратором.\n".encode())
                        sock.close()
                    except:
                        pass
                    del clients[sock]
                    broadcast(f"SYSTEM@{user} був вигнаний з чату.\n".encode())
                    break

    else:
        client_socket.sendall("SYSTEM@Невідома команда.\n".encode())


def handle_client(client_socket):
    """Основная функция работы с клиентом."""
    username = None
    try:
        while True:
            data = client_socket.recv(4096)
            if not data:
                break

            msg = data.decode().strip()
            parts = msg.split("@", 3)
            msg_type = parts[0]

            # JOIN
            if msg_type == "JOIN" and len(parts) >= 2:
                username = parts[1]
                with lock:
                    clients[client_socket] = username
                broadcast(f"JOIN@{username}\n".encode(), exclude_socket=client_socket)
                print(f"{username} приєднався до чату")

            # TEXT
            elif msg_type == "TEXT" and len(parts) >= 3:
                author = parts[1]
                message = parts[2]

                # Команды
                if message.startswith("/"):
                    handle_command(author, message, client_socket)
                else:
                    broadcast(data, exclude_socket=client_socket)

            # PRIVATE
            elif msg_type == "PRIVATE" and len(parts) >= 4:
                sender = parts[1]
                target = parts[2]
                message = parts[3]
                send_private(sender, target, message)

    except Exception as e:
        print("Помилка клієнта:", e)
    finally:
        with lock:
            if client_socket in clients:
                username = clients.pop(client_socket)
                broadcast(f"LEAVE@{username}\n".encode())
                print(f"{username} вийшов з чату")
        client_socket.close()


# 🟢 ВОТ ТУТ ДОЛЖНО БЫТЬ НА НУЛЕВОМ УРОВНЕ
def main():
    """Запуск сервера."""
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(5)
    print(f"Сервер запущено на {HOST}:{PORT}")

    try:
        while True:
            client_socket, addr = server_socket.accept()
            print(f"Підключено клієнта {addr}")
            t = threading.Thread(target=handle_client, args=(client_socket,))
            t.daemon = True
            t.start()
    except KeyboardInterrupt:
        print("\nЗупиняємо сервер...")
    finally:
        server_socket.close()


if __name__ == "__main__":
    main()
