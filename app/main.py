import socket
from argparse import ArgumentParser
from pathlib import Path
from threading import Thread

from app.constants import HTTP_END, HTTP_GET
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
        content_length = int(request.headers.get("content-length", "0"))
        body = bytearray(request.body[:content_length])

        while len(body) < content_length:
            remaining = content_length - len(body)
            chunk = connection.recv(min(4096, remaining))
            if not chunk:
                return
            body.extend(chunk)

        request.body = bytes(body)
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
    mode = "rb" if request.method == HTTP_GET else "wb"
    try:
        with open(path, mode) as file:
            response_body = b""
            status_code = 201

            if request.method == HTTP_GET:
                response_body = file.read()
                status_code = 200
            else:
                file.write(request.body)
            response = Response(status_code=status_code, headers={'content-type': 'application/octet-stream', 'content-length': str(len(response_body))}, body=response_body)
    except FileNotFoundError:
        response = Response(status_code=404)

    return response

if __name__ == "__main__":
    main()
