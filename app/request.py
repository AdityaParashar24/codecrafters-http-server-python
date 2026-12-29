import re
from dataclasses import dataclass
from http import HTTPStatus

from app.constants import HTTP_DELIMITER


TOKEN = re.compile(rb"[!#$%&'*+\-.^_\x60|~0-9A-Za-z]+")
TARGET_CONTROL = re.compile(rb"[\x00-\x20\x7f]")
HEADER_CONTROL = re.compile(rb"[\x00-\x08\x0a-\x1f\x7f]")


@dataclass(frozen=True)
class Request:
    method: bytes
    target: bytes
    protocol: bytes
    headers: dict[str, str]
    body: bytes

    @property
    def path(self) -> bytes:
        return self.target.partition(b"?")[0]


class RequestError(Exception):
    def __init__(self, status: HTTPStatus) -> None:
        super().__init__(status.phrase)
        self.status = status


def parse_request_head(head: bytes) -> tuple[bytes, bytes, bytes, dict[str, str]]:
    request_line, *header_lines = head.split(HTTP_DELIMITER)
    parts = request_line.split(b" ")
    if len(parts) != 3:
        raise RequestError(HTTPStatus.BAD_REQUEST)

    method, target, protocol = parts
    if not TOKEN.fullmatch(method) or not target.startswith(b"/") or TARGET_CONTROL.search(target):
        raise RequestError(HTTPStatus.BAD_REQUEST)
    if not re.fullmatch(rb"HTTP/[0-9]\.[0-9]", protocol):
        raise RequestError(HTTPStatus.BAD_REQUEST)
    if protocol not in (b"HTTP/1.0", b"HTTP/1.1"):
        raise RequestError(HTTPStatus.HTTP_VERSION_NOT_SUPPORTED)

    headers: dict[str, str] = {}
    for line in header_lines:
        name, separator, value = line.partition(b":")
        if not separator or not TOKEN.fullmatch(name) or HEADER_CONTROL.search(value):
            raise RequestError(HTTPStatus.BAD_REQUEST)
        key = name.decode("ascii").lower()
        if key in ("content-length", "host") and key in headers:
            raise RequestError(HTTPStatus.BAD_REQUEST)
        headers[key] = value.strip(b" \t").decode("latin-1")

    if protocol == b"HTTP/1.1" and "host" not in headers:
        raise RequestError(HTTPStatus.BAD_REQUEST)
    return method, target, protocol, headers


def validate_body_headers(headers: dict[str, str], *, max_body_bytes: int) -> int:
    if "transfer-encoding" in headers:
        if "content-length" in headers:
            raise RequestError(HTTPStatus.BAD_REQUEST)
        raise RequestError(HTTPStatus.NOT_IMPLEMENTED)

    value = headers.get("content-length", "0")
    if not value.isascii() or not value.isdecimal():
        raise RequestError(HTTPStatus.BAD_REQUEST)
    try:
        content_length = int(value)
    except ValueError as error:
        raise RequestError(HTTPStatus.BAD_REQUEST) from error

    if content_length > max_body_bytes:
        raise RequestError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
    if "expect" in headers:
        raise RequestError(HTTPStatus.EXPECTATION_FAILED)
    return content_length
