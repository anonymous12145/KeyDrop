import socket
import sys

HOST = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
PORT = 9000

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(5)
    print(f"Listening on {HOST}:{PORT}")

    while True:
        conn, addr = s.accept()
        with conn:
            client_ip, client_port = addr[0], addr[1]
            print(f"Connected by client IP {client_ip}, port {client_port}")

            msg = conn.recv(1024)
            if not msg:
                continue

            local_ip = conn.getsockname()[0]
            reply = "LOCAL" if (client_ip == "127.0.0.1" or client_ip == local_ip) else "REMOTE"
            conn.sendall(reply.encode("utf-8"))

            # Wait for client to close the connection (EOF)
            while conn.recv(1024):
                pass
            print(f"Client {client_ip}:{client_port} closed connection")