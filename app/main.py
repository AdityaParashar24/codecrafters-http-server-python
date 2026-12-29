from argparse import ArgumentParser
from pathlib import Path

from app.server import serve


def main() -> None:
    parser = ArgumentParser()
    parser.add_argument("--directory", type=Path)
    serve(parser.parse_args().directory)


if __name__ == "__main__":
    main()
