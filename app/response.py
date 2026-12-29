from app.constants import HTTP_DELIMITER, HTTP_END

STATUS_DESCRIPTION: dict[int, str] = {
    200: "OK",
    201: "Created",
    404: "Not Found",
}

class Response:
    def __init__(
        self,
        body: bytes = b"",
        headers: dict[str, str] | None = None,
        status_code: int = 200,
    ) -> None:
        self.body: bytes = body
        self.headers: dict[str, str] = {
            name.lower(): value for name, value in (headers or {}).items()
        }
        self.headers.setdefault("content-length", str(len(self.body)))
        self.headers.setdefault("content-type", "text/plain")

        self.status_code: int = status_code

    @property
    def status_line(self) -> bytes:
        return f"HTTP/1.1 {self.status_code} {STATUS_DESCRIPTION[self.status_code]}".encode()

    def get_response_headers(self) -> list[bytes]:
        headers: list[bytes] = []
        for key, value in self.headers.items():
            headers.append(f"{key}: {value}".encode())
        return headers

    def as_bytes(self) -> bytes:
        response: bytes = self.status_line

        if self.headers:
            response += HTTP_DELIMITER
            response += HTTP_DELIMITER.join(self.get_response_headers())

        response += HTTP_END
        response += self.body

        return response
