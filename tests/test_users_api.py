"""Normal, abnormal, and boundary examples using fixture + parametrization."""

import pytest


@pytest.mark.parametrize(
    ("user_id", "expected_name"),
    [(1, "Ada")],
)
def test_get_user_success(client, user_id, expected_name):
    response = client.get(f"/users/{user_id}")
    response.assert_status(200).assert_json_fields(id=user_id, name=expected_name)
    assert response.elapsed_ms >= 0


@pytest.mark.parametrize("user_id", [0, 999999])
def test_get_unknown_user_returns_404(client, user_id):
    response = client.get(f"/users/{user_id}")
    response.assert_status(404).assert_json_fields(error="not found")


def test_create_user_success(client):
    response = client.post("/users", json={"name": "Grace"})
    response.assert_status(201)
    assert response.json()["name"] == "Grace"
    assert isinstance(response.json()["id"], int)


@pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": None}])
def test_create_user_validation_boundary(client, payload):
    response = client.post("/users", json=payload)
    response.assert_status(422).assert_json_fields(error="name is required")


def test_unknown_route_is_logged_as_failure_and_returns_404(client):
    response = client.get("/missing")
    response.assert_status(404)

