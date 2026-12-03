import socket

s = socket.socket()
print("Socket Created")
s.bind(("localhost", 9000))

s.listen(1)
print("Accepting Connections")

while True:
    c, addr = s.accept()
    print(f"Server connected with {addr}")

    if(addr[0] == s.getsockname()[0]):
        c.send(bytes("LOCAL", "utf-8"))
    else:
        c.send(bytes("REMOTE", "utf-8"))

    c.close()
