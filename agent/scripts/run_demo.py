"""Run the independent recovery demo with python -m scripts.run_demo."""

import argparse
import json

from fastapi.testclient import TestClient

from app.backend import FIXTURES
from app.config import Settings
from app.main import create_app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=argparse.FileType("r", encoding="utf-8-sig"))
    arguments = parser.parse_args()
    payload = (
        json.load(arguments.request)
        if arguments.request
        else json.loads((FIXTURES / "recovery_request.json").read_text(encoding="utf-8-sig"))
    )
    with TestClient(create_app(Settings())) as client:
        response = client.post("/api/v1/recovery", json=payload)
    print(json.dumps(response.json(), indent=2))
    if response.is_error:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
