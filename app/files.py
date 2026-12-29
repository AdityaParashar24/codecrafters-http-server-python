import errno
import os
from pathlib import Path

from app.constants import HTTP_GET, HTTP_POST
from app.request import Request
from app.response import Response


def handle_file_request(request: Request, directory: Path, raw_filename: bytes) -> Response:
    if request.method not in (HTTP_GET, HTTP_POST):
        return Response(status_code=405, headers={"allow": "GET, POST"})

    try:
        filename = raw_filename.decode()
    except UnicodeDecodeError:
        return Response(status_code=400)

    if filename in ("", ".", "..") or any(char in filename for char in ("/", "\\", "\0")):
        return Response(status_code=400)

    path = directory / filename
    headers = {"content-type": "application/octet-stream"}
    try:
        if request.method == HTTP_GET:
            with open(path, "rb", opener=_open_without_symlinks) as file:
                return Response(body=file.read(), headers=headers)

        with open(path, "wb", opener=_open_without_symlinks) as file:
            file.write(request.body)
        return Response(status_code=201, headers=headers)
    except (FileNotFoundError, IsADirectoryError):
        return Response(status_code=404)
    except PermissionError:
        return Response(status_code=403)
    except OSError as error:
        if error.errno == errno.ELOOP:
            return Response(status_code=403)
        if error.errno == errno.ENAMETOOLONG:
            return Response(status_code=400)
        raise


def _open_without_symlinks(path: str, flags: int) -> int:
    return os.open(path, flags | os.O_NOFOLLOW)
