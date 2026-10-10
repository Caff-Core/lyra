from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import AppError, register_error_handlers


class Payload(BaseModel):
    count: int


def make_client() -> TestClient:
    app = FastAPI()
    register_error_handlers(app)

    @app.get("/app-error")
    def raise_app_error() -> None:
        raise AppError(409, "conflict_thing", "Already exists", {"id": "x"})

    @app.post("/validate")
    def validate(payload: Payload) -> Payload:
        return payload

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("/secret/path/leak")

    return TestClient(app, raise_server_exceptions=False)


def test_app_error_shape() -> None:
    response = make_client().get("/app-error")
    assert response.status_code == 409
    assert response.json() == {
        "error": {
            "code": "conflict_thing",
            "message": "Already exists",
            "details": {"id": "x"},
        }
    }


def test_not_found_shape() -> None:
    response = make_client().get("/missing")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_validation_error_does_not_echo_input() -> None:
    response = make_client().post("/validate", json={"count": "secret-value"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["loc"] == ["body", "count"]
    assert "secret-value" not in response.text


def test_unhandled_error_hides_internals() -> None:
    response = make_client().get("/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "/secret/path" not in response.text
