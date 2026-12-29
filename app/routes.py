from pathlib import Path

from app.files import handle_file_request
from app.request import Request
from app.response import Response


def route_request(request: Request, directory: Path | None) -> Response:
    path = request.path
    if path == b"/":
        return Response()
    if path.startswith(b"/echo/"):
        return Response(body=path.removeprefix(b"/echo/"))
    if path == b"/user-agent":
        return Response(body=request.headers.get("user-agent", "").encode("latin-1"))
    file_prefix = b"/files/"
    if path.startswith(file_prefix) and directory is not None:
        return handle_file_request(request, directory, path.removeprefix(file_prefix))
    return Response(status_code=404)
