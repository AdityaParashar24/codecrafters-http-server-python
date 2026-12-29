import socket
from http import HTTPStatus
from pathlib import Path
from threading import Thread
from time import monotonic

from app.constants import HTTP_END
from app.request import Request, RequestError, parse_request_head, validate_body_headers
from app.response import Response, apply_content_encoding
from app.routes import route_request


READ_TIMEOUT_SECONDS = 5
WRITE_TIMEOUT_SECONDS = 5
MAX_HEADER_BYTES = 16 * 1024
MAX_BODY_BYTES = 10 * 1024 * 1024
RECV_CHUNK_BYTES = 4096


def serve(directory: Path | None) -> None:
    with socket.create_server(("localhost", 4221)) as listener:
        while True:
            connection, _ = listener.accept()
            Thread(target=handle_connection, args=(connection, directory), daemon=True).start()


def handle_connection(connection: socket.socket, directory: Path | None) -> None:
    with connection:
        buffer = bytearray()
        while True:
            close_after_response = True
            try:
                request = read_request(connection, buffer)
            except RequestError as error:
                response = Response(status_code=error.status)
            except TimeoutError:
                if not buffer:
                    return
                response = Response(status_code=HTTPStatus.REQUEST_TIMEOUT)
            except ConnectionError:
                return
            else:
                if request is None:
                    return
                response = route_request(request, directory)
                apply_content_encoding(response, request.headers.get("accept-encoding", ""))

                connection_options = request.headers.get("connection", "").lower().split(",")
                close_after_response = request.protocol == b"HTTP/1.0" or "close" in (
                    option.strip() for option in connection_options
                )

            if close_after_response:
                response.headers["connection"] = "close"
            connection.settimeout(WRITE_TIMEOUT_SECONDS)
            try:
                connection.sendall(response.as_bytes())
            except (ConnectionError, TimeoutError):
                return
            if close_after_response:
                return


def read_request(connection: socket.socket, buffer: bytearray) -> Request | None:
    deadline = monotonic() + READ_TIMEOUT_SECONDS

    while (header_end := buffer.find(HTTP_END)) == -1:
        remaining = MAX_HEADER_BYTES - len(buffer)
        if remaining == 0:
            raise RequestError(HTTPStatus.REQUEST_HEADER_FIELDS_TOO_LARGE)
        chunk = _recv(connection, remaining, deadline)
        if not chunk:
            return None
        buffer.extend(chunk)

    method, target, protocol, headers = parse_request_head(bytes(buffer[:header_end]))
    content_length = validate_body_headers(headers, max_body_bytes=MAX_BODY_BYTES)

    body_start = header_end + len(HTTP_END)
    request_end = body_start + content_length
    while len(buffer) < request_end:
        chunk = _recv(connection, request_end - len(buffer), deadline)
        if not chunk:
            return None
        buffer.extend(chunk)

    body = bytes(buffer[body_start:request_end])
    del buffer[:request_end]
    return Request(method=method, target=target, protocol=protocol, headers=headers, body=body)


def _recv(connection: socket.socket, remaining: int, deadline: float) -> bytes:
    timeout = deadline - monotonic()
    if timeout <= 0:
        raise TimeoutError
    connection.settimeout(timeout)
    return connection.recv(min(RECV_CHUNK_BYTES, remaining))
