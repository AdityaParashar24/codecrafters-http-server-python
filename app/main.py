import socket


def main():
    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    connection, address = server_socket.accept()

    while True:
        data = connection.recv(1024)
        print("Here is data", data)
        print("Here is data split", data.split())
        path = data.split()[1].decode('utf-8')
        print("Here is path", path)
        send_response(connection, path)


def send_response(connection, path):
    if path == "/":
        connection.sendall(b"HTTP/1.1 200 OK\r\n\r\n")
    elif "echo" not in path:
        connection.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")
    else:
        response_body = path.split('/')[-1].encode('utf-8')
        connection.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: %d\r\n\r\n%b" % (
            len(response_body), response_body))


if __name__ == "__main__":
    main()
