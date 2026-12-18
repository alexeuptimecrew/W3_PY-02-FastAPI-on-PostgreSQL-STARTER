from pathlib import Path

import yaml

from orders.main import app


def status_codes(doc: dict) -> set[tuple[str, str, str]]:      # (path, method, code) for every response
    return {
        (path, method, code)
        for path, ops in doc["paths"].items()
        for method, op in ops.items()
        for code in op["responses"]
    }


def test_app_covers_the_agreed_spec() -> None:
    agreed = yaml.safe_load((Path(__file__).parent / "orders-api.yaml").read_text())
    missing = status_codes(agreed) - status_codes(app.openapi())
    assert missing == set(), f"spec promises these, app doesn't: {sorted(missing)}"
