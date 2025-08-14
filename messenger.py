import argparse
import socket
import threading
import os
import sys

# ------------------------- Общие функции -------------------------

def clear_screen():
    """Очистка экрана в зависимости от ОС"""
    os.system('cls' if os.name == 'nt' else 'clear')

# ------------------------- Серверная часть (с поддержкой Render) -------------------------

def start_server(host, port):
    """Запуск сервера с поддержкой HTTP health check"""
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((host, port))
    server_socket.listen(10)
    
    print(f"════════════════════════════════════════")
    print(f"🚀 Сервер запущен на {host}:{port}")
    print(f"════════════════════════════════════════")
    print("Ожидание подключений... (Ctrl+C для выхода)")

    clients = {}
    
    def broadcast(message, sender=None, nickname=""):
        if nickname:
            formatted_msg = f"[{nickname}] {message.decode()}".encode()
        else:
            formatted_msg = message
            
        for client in list(clients.keys()):
            if client != sender:
                try:
                    client.send(formatted_msg)
                except:
                    pass

    def handle_client(client_socket, address, nickname):
        clients[client_socket] = nickname
        print(f"[+] {nickname} подключился ({address[0]})")
        broadcast(f"{nickname} вошёл в чат!".encode(), sender=None)
        
        while True:
            try:
                message = client_socket.recv(1024)
                if not message:
                    break
                broadcast(message, sender=client_socket, nickname=nickname)
            except:
                break

        del clients[client_socket]
        client_socket.close()
        broadcast(f"{nickname} покинул чат.".encode(), sender=None)
        print(f"[-] {nickname} отключился")

    try:
        while True:
            client_socket, address = server_socket.accept()
            
            # Проверяем, является ли подключение HTTP health check
            try:
                data = client_socket.recv(1024, socket.MSG_PEEK)
                if data and data.startswith(b'GET'):
                    # Это HTTP-запрос от Render
                    request = client_socket.recv(1024)
                    response = b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\nMessenger Server is Running"
                    client_socket.send(response)
                    client_socket.close()
                    continue
            except:
                pass
            
            # Если не HTTP, то это клиент мессенджера
            try:
                nickname = client_socket.recv(1024).decode().strip()
                if not nickname:
                    client_socket.close()
                    continue
            except:
                client_socket.close()
                continue
                
            # Запускаем обработчик клиента
            thread = threading.Thread(
                target=handle_client,
                args=(client_socket, address, nickname),
                daemon=True
            )
            thread.start()
            
    except KeyboardInterrupt:
        print("\nСервер остановлен")
        server_socket.close()
    except Exception as e:
        print(f"Ошибка сервера: {e}")
        server_socket.close()

# ------------------------- Клиентская часть -------------------------

def start_client(server_host, server_port):
    """Запуск клиента мессенджера"""
    def receive_messages():
        """Поток для получения сообщений"""
        while True:
            try:
                message = client_socket.recv(1024).decode()
                print(f"\r{message}\n> ", end="")
            except:
                print("\r🔌 Соединение с сервером потеряно")
                os._exit(1)

    clear_screen()
    print("════════════════════════════════════════")
    print("       🚀 ПРОСТОЙ МЕССЕНДЖЕР")
    print("════════════════════════════════════════")
    
    nickname = input("Введите ваш ник: ")
    
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        client_socket.connect((server_host, server_port))
        client_socket.send(nickname.encode())
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return

    receive_thread = threading.Thread(target=receive_messages, daemon=True)
    receive_thread.start()
    
    print("════════════════════════════════════════")
    print("Подключено к серверу! (exit для выхода)")
    print("════════════════════════════════════════")
    
    while True:
        try:
            message = input("> ")
            if message.lower() == 'exit':
                break
            client_socket.send(message.encode())
        except KeyboardInterrupt:
            break

    client_socket.close()
    print("Отключено от сервера")

# ------------------------- Основная программа -------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Simple Messenger')
    parser.add_argument('--server', action='store_true', help='Run in server mode')
    parser.add_argument('--client', action='store_true', help='Run in client mode')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Server host (default: 0.0.0.0)')
    parser.add_argument('--port', type=int, default=0, help='Server port (default: 0 - use PORT env or 65432)')
    
    args = parser.parse_args()
    
    # Определяем порт для сервера
    if args.port == 0:
        server_port = int(os.environ.get('PORT', 65432))
    else:
        server_port = args.port
    
    if args.server:
        start_server(args.host, server_port)
    elif args.client:
        server_host = input("Введите IP сервера: ") if not args.host else args.host
        server_port = int(input("Введите порт сервера: ")) if args.port == 0 else args.port
        start_client(server_host, server_port)
    else:
        print("Выберите режим запуска:")
        print("  Сервер: python messenger.py --server")
        print("  Клиент: python messenger.py --client")
        print("\nДополнительные параметры:")
        print("  --host HOST (серверный IP)")
        print("  --port PORT (номер порта)")
