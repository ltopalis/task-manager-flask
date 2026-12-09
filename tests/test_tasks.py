import pytest


@pytest.mark.parametrize(
    "method, url",
    [("post", "/tasks"), ("get", "/tasks"), ("get", "/tasks/1"),
     ("patch", "/tasks/1"), ("delete", "/tasks/1")],
)
def test_endpoint_without_token(client, method, url):
    match method:
        case "post":
            request = client.post
        case "get":
            request = client.get
        case "patch":
            request = client.patch
        case "delete":
            request = client.delete

    r = request(url)

    assert r.status_code == 401


def test_create_task_success(client, make_headers):
    header = make_headers("a@example.com")

    payload = {
        "title": "new_item",
        "description": "this is a description"
    }

    r = client.post("/tasks", json=payload, headers=header)
    assert r.status_code == 201
    task_id = r.get_json()["id"]

    r = client.get(f"/tasks/{task_id}", headers=header)

    body = r.get_json()

    assert payload["description"] == body["description"]
    assert payload["title"] == body["title"]
    assert not body["done"]


@pytest.mark.parametrize(
    "payload",
    [{}, {"title": ""}, {"title": "x" * 201}]
)
def test_create_task_invalid_payload_is_422(client, make_headers, payload):
    header = make_headers("a@example.com")

    r = client.post("/tasks", json=payload, headers=header)

    assert r.status_code == 422


def test_client_cannot_set_owner_id(client, make_headers):
    headerA = make_headers("a@example.com")
    headerB = make_headers("b@example.com")
    a_id = client.get("/auth/me", headers=headerA).get_json()["id"]

    r = client.post(
        "/tasks", json={"title": "t", "owner_id": a_id}, headers=headerB)
    assert r.status_code == 201
    task_id = r.get_json()["id"]

    assert client.get(f"/tasks/{task_id}", headers=headerB).status_code == 200
    assert client.get(f"/tasks/{task_id}", headers=headerA).status_code == 404


def test_filter_tasks(client, make_headers):
    header = make_headers("a@example.com")

    id1 = client.post(
        "/tasks", json={"title": "open"}, headers=header).get_json()["id"]
    id2 = client.post(
        "/tasks", json={"title": "finished"}, headers=header).get_json()["id"]

    r = client.patch(f"/tasks/{id2}", json={"done": True}, headers=header)
    assert r.status_code == 200

    open_ids = [t["id"]
                for t in client.get("/tasks?done=false", headers=header).get_json()]
    done_ids = [t["id"]
                for t in client.get("/tasks?done=true", headers=header).get_json()]

    assert open_ids == [id1]
    assert done_ids == [id2]


def test_pagination(client, make_headers):
    header = make_headers("a@example.com")

    ids = []
    for i in range(3):
        payload = {
            "title": f"string{i}",
            "description": f"description string{i**2}"
        }
        r = client.post("/tasks", json=payload, headers=header)
        assert r.status_code == 201
        body = r.get_json()
        ids.append(body["id"])

    r = client.get("/tasks?limit=2", headers=header)
    body = r.get_json()
    assert len(body) == 2
    assert body[0]["id"] == ids[0]
    assert body[1]["id"] == ids[1]

    r = client.get("/tasks?skip=2", headers=header)
    body = r.get_json()
    assert len(body) == 1
    assert body[0]["id"] == ids[2]

    r = client.get("/tasks?limit=1000", headers=header)
    assert r.status_code == 422

    r = client.get("/tasks?skip=-1", headers=header)
    assert r.status_code == 422


def test_patch_done(client, make_headers):
    header = make_headers("a@example.com")

    payload = {
        "title": "string",
        "description": "stringstring"
    }
    r = client.post("/tasks", json=payload, headers=header)
    assert r.status_code == 201
    body1 = r.get_json()

    r = client.patch(
        f"/tasks/{body1['id']}", json={"done": True}, headers=header)
    assert r.status_code == 200
    body2 = r.get_json()

    assert all([body1[k] == body2[k] for k in body1.keys() if k != "done"])
    assert body2["done"] is True


def test_user_isolation(client, make_headers):
    header1 = make_headers("a@example.com")
    header2 = make_headers("b@example.com")

    payload = {
        "title": "string",
        "description": "stringstring"
    }
    r = client.post("/tasks", json=payload, headers=header1)
    initial_body = r.get_json()
    task_id = initial_body["id"]

    r = client.get(f"/tasks/{task_id}", headers=header2)
    assert r.status_code == 404

    r = client.patch(f"/tasks/{task_id}", json={"done": True}, headers=header2)
    assert r.status_code == 404

    r = client.delete(f"/tasks/{task_id}", headers=header2)
    assert r.status_code == 404

    r = client.get(f"/tasks/{task_id}", headers=header1)
    body = r.get_json()

    assert body == initial_body

    r = client.get("/tasks", headers=header2)
    body = r.get_json()
    assert body == []


@pytest.mark.parametrize("payload",
                         [{"title": None}, {"done": None}])
def test_patch_null_not_allowed_fields(client, make_headers, payload):
    header = make_headers("a@example.com")
    task_id = client.post(
        "/tasks", json={"title": "t"}, headers=header).get_json()["id"]

    r = client.patch(f"/tasks/{task_id}", json=payload, headers=header)

    assert r.status_code == 422


def test_patch_null_description_clears_it(client, make_headers):
    header = make_headers("a@example.com")
    task_id = client.post(
        "/tasks",
        json={"title": "t", "description": "old"},
        headers=header
    ).get_json()["id"]

    r = client.patch(f"/tasks/{task_id}",
                     json={"description": None}, headers=header)

    assert r.status_code == 200
    assert r.get_json()["description"] is None


def test_delete_task(make_headers, client):
    header = make_headers("a@example.com")

    task_id = client.post(
        "/tasks",
        json={"title": "t", "description": "old"},
        headers=header
    ).get_json()["id"]

    r = client.delete(f"/tasks/{task_id}", headers=header)

    assert r.status_code == 204

    r = client.get(f"/tasks/{task_id}", headers=header)
    assert r.status_code == 404


def test_unknown_task(make_headers, client):
    header = make_headers("a@example.com")

    r = client.get("/tasks/9999", headers=header)
    assert r.status_code == 404
