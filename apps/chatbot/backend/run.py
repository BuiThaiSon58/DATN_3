import argparse
from pathlib import Path
import sys


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.settings import profile


def serve(host: str | None = None, port: int | None = None) -> None:
    import uvicorn

    settings = profile("chatbot")
    uvicorn.run("apps.chatbot.backend.app.main:app", host=host or settings["host"],
                port=settings["port"] if port is None else port)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start the financial PDF chatbot backend")
    parser.add_argument("--host")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    serve(args.host, args.port)

