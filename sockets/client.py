import socket
import sys

SERVER_IP = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = 9000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as c:
    c.connect((SERVER_IP, PORT))
    c.sendall(b"hello")
    reply = c.recv(1024).decode("utf-8")
    print(f"Server replied: {reply}")
    input("Connection is open. Press Enter to close...")