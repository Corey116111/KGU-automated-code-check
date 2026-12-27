"""Integration test. Run only against disposable databases with Piston available."""
import os
import time
from datetime import datetime, timedelta, timezone

import httpx
import pytest


@pytest.mark.skipif(
    not (os.getenv("TEST_TASK_URL") and os.getenv("TEST_SUBMISSION_URL")),
    reason="Requires disposable task and submission services",
)
def test_roles():
    tasks = os.environ["TEST_TASK_URL"] + "/api"
    submissions = os.environ["TEST_SUBMISSION_URL"] + "/api/submissions"
    with httpx.Client(timeout=40) as client:
        def request(method, url, status, token="", body=None):
            headers = {"Cookie": f"kgu_session={token}", "X-Mode": "teacher"}
            response = client.request(method, url, headers=headers, json=body)
            assert response.status_code == status, (method, url, response.status_code, response.text[:150])
            return response

        def login(role):
            response = request("POST", tasks + "/auth/login", 200, body={
                "username": role, "password": role + "123",
            })
            assert response.json()["role"] == role
            assert "httponly" in response.headers["set-cookie"].lower()
            return response.cookies["kgu_session"]

        bank = tasks + "/tasks"
        request("GET", bank, 401)
        request("GET", submissions, 401)
        request("POST", tasks + "/auth/login", 401, body={"username":"teacher", "password":"wrong"})
        teacher, student = login("teacher"), login("student")
        assert request("GET", tasks + "/auth/me", 200, student).json()["user_id"] == "u1"
        draft = dict(title="Echo", description="Echo", topic="IO", difficulty="Easy",
                     test_cases=[dict(input_data="1", expected_output="1", is_public=True),
                                 dict(input_data="2", expected_output="2", is_public=False)])
        request("POST", bank, 403, student, draft)
        task = request("POST", bank, 200, teacher, draft).json()
        url = bank + "/" + task["task_id"]
        request("PATCH", url + "/edit", 403, student, {"title": "Changed"})
        request("DELETE", url, 403, student)
        request("GET", url + "/judge", 403, student)
        assert len(request("GET", url + "?student=t1", 200, student).json()["test_cases"]) == 1
        cases = url + "/test-cases"
        assert len(request("GET", cases, 200, student).json()) == 1
        hidden = cases + "/" + str(task["test_cases"][1]["test_id"])
        request("GET", hidden, 404, student)
        request("GET", hidden, 200, teacher)
        payload = dict(task_id=task["task_id"], language_code="python", source_code="print(input())")
        request("POST", submissions, 403, teacher, payload)
        request("POST", submissions, 422, student, dict(payload, student_id="another"))
        due = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        request("POST", url + "/assignments", 200, teacher, dict(kind="student", target="u2", deadline=due))
        request("GET", url + "?student=u2", 403, student)
        request("GET", cases, 403, student)
        request("POST", submissions, 403, student, payload)
        request("POST", url + "/assignments", 200, teacher, dict(kind="student", target="u1", deadline=due))
        run = request("POST", submissions + "/run", 200, student, dict(payload, stdin="42")).json()
        assert run["stdout"].strip() == "42"
        sub = request("POST", submissions, 202, student, payload).json()
        report = submissions + "/" + sub["submission_id"]
        for _ in range(60):
            result = request("GET", report, 200, student).json()
            if result["status"] in ("done", "error"):
                break
            time.sleep(0.5)
        assert result["verdict"] == "Accepted" and len(result["results"]) == 2
        assert result["results"][1]["expected_output"] is None
        assert request("GET", report, 200, teacher).json()["student_id"] == "u1"
        request("GET", report + "/integrity", 403, student)
        assert request("GET", report + "/integrity", 200, teacher).json()["run_count"] == 1
        request("POST", report + "/appeal", 403, teacher, {"comment":"test"})
        request("POST", report + "/appeal", 200, student, {"comment":"test"})
        request("POST", tasks + "/auth/logout", 204, student)
        request("GET", report, 401, student)
        request("GET", bank, 401, student)
        request("POST", tasks + "/auth/logout", 204, teacher)
        request("GET", report + "/integrity", 401, teacher)
