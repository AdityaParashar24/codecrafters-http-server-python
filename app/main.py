import socket
from threading import Thread

from app.constants import HTTP_END
from app.request import Request
from app.response import Response


def main():
    with socket.create_server(("localhost", 4221), reuse_port=True) as server_socket:
        while True:
            connection, _ = server_socket.accept()
            Thread(target=handle_connection, args=(connection,), daemon=True).start()

def handle_connection(connection: socket.socket):
    with connection:
        data = bytearray()

        while HTTP_END not in data:
            chunk = connection.recv(4096)
            if not chunk:
                return
            data.extend(chunk)

        request = Request(bytes(data))
        print("Request is here", request)
        send_response(connection, request)


def send_response(connection: socket.socket, request: Request) -> None:
    if request.url == b"/":
        response = Response()
    elif request.url.startswith(b"/echo/"):
        response = Response(body=request.url.removeprefix(b"/echo/"))
    elif request.url == b"/user-agent":
        response = Response(body=request.headers.get("user-agent", "").encode())
    elif request.url.startswith(b"/files"):
        response = build_files_endpoint_response(request)
    else:
        response = Response(status_code=404)

    response.headers["connection"] = "close"
    connection.sendall(response.as_bytes())

def build_files_endpoint_response(request: Request) -> Response:
    try:
        with open(request.url, "rb") as file:
            file_content = file.read()
            response = Response(headers={'cpntent-type': 'application/octet-stream', 'content-length': str(len(file_content))}, body=file_content)
    except FileNotFoundError:
        response = Response(status_code=404)

    return response

if __name__ == "__main__":
    main()
