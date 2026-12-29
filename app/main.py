import socket
from argparse import ArgumentParser
from pathlib import Path
from threading import Thread

from app.constants import HTTP_END
from app.request import Request
from app.response import Response


def main():
    parser = ArgumentParser()
    parser.add_argument("--directory", type=Path)
    directory = parser.parse_args().directory

    with socket.create_server(("localhost", 4221), reuse_port=True) as server_socket:
        while True:
            connection, _ = server_socket.accept()
            Thread(target=handle_connection, args=(connection,directory,), daemon=True).start()

def handle_connection(connection: socket.socket, directory: Path) -> None:
    with connection:
        data = bytearray()

        while HTTP_END not in data:
            chunk = connection.recv(4096)
            if not chunk:
                return
            data.extend(chunk)

        request = Request(bytes(data))
        print("Request is here", request)
        send_response(connection, request, directory)


def send_response(connection: socket.socket, request: Request, directory: Path) -> None:
    if request.url == b"/":
        response = Response()
    elif request.url.startswith(b"/echo/"):
        response = Response(body=request.url.removeprefix(b"/echo/"))
    elif request.url == b"/user-agent":
        response = Response(body=request.headers.get("user-agent", "").encode())
    elif request.url.startswith(b"/files"):
        response = build_files_endpoint_response(request, directory)
    else:
        response = Response(status_code=404)

    response.headers["connection"] = "close"
    connection.sendall(response.as_bytes())

def build_files_endpoint_response(request: Request, directory: Path) -> Response:
    filename = request.url.removeprefix(b"/files/")
    path = directory / filename.decode()
    try:
        with open(path, "rb") as file:
            file_content = file.read()
            response = Response(headers={'content-type': 'application/octet-stream', 'content-length': str(len(file_content))}, body=file_content)
    except FileNotFoundError:
        response = Response(status_code=404)

    return response

if __name__ == "__main__":
    main()
