import socket

from app.constants import HTTP_END
from app.request import Request
from app.response import Response


def main():
    def send_response(connection: socket.socket, request: Request) -> None:
        if request.url == b"/":
            response = Response()
        elif request.url.startswith(b"/echo/"):
            response = Response(body=request.url.removeprefix(b"/echo/"))
        elif request.url == b"/user-agent":
            response = Response(body=request.headers.get("user-agent", "").encode())
        else:
            response = Response(status_code=404)

        response.headers["connection"] = "close"
        connection.sendall(response.as_bytes())

    with socket.create_server(("localhost", 4221), reuse_port=True) as server_socket:
        while True:
            connection, _ = server_socket.accept()
            with connection:
                data = connection.recv(4096)
                if HTTP_END not in data:
                    continue

                request = Request(data)
                print("Request is here", request)
                send_response(connection, request)


if __name__ == "__main__":
    main()
