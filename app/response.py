from http import HTTPStatus

from app.constants import HTTP_DELIMITER


class Response:
    def __init__(
        self,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
        status_code: int = HTTPStatus.OK,
    ) -> None:
        self.body: bytes = body
        self.headers: dict[str, str] = {
            name.lower(): value for name, value in (headers or {}).items()
        }
        self.headers["content-length"] = str(len(self.body))
        self.headers.setdefault("content-type", "text/plain")

        self.status_code = HTTPStatus(status_code)

    @property
    def status_line(self) -> bytes:
        return f"HTTP/1.1 {self.status_code.value} {self.status_code.phrase}".encode()

    def as_bytes(self) -> bytes:
        header_lines = [f"{key}: {value}".encode() for key, value in self.headers.items()]
        return HTTP_DELIMITER.join((self.status_line, *header_lines, b"", self.body))
