from app.constants import HTTP_END, HTTP_DELIMITER


class Request:
    def __init__(self, raw_bytes: bytes):
        request_line, headers, body = self.parse_request(raw_bytes)
        method, url, protocol = request_line.split(b" ")

        self.url: bytes = url
        self.method: bytes = method
        self.protocol: bytes = protocol
        self.headers: dict[str, str] = headers
        self.body: bytes = body

    @staticmethod
    def parse_request(raw_bytes: bytes) -> tuple[bytes, dict[str, str], bytes]:
        head, data = raw_bytes.split(HTTP_END, maxsplit=1)
        request_line, *headers_raw = head.split(HTTP_DELIMITER)
        headers: dict[str, str] = {}
        for header in headers_raw:
            key, value = header.split(b":", maxsplit=1)
            headers[key.decode().lower()] = value.strip(b" \t").decode()

        return request_line, headers, data

    def __str__(self) -> str:
        return f"{self.method.decode()} {self.url.decode()}, {self.headers}, {self.protocol}, {self.body}"
