"""Integration test. Run only against disposable databases with Piston available."""
import os
import time
from uuid import uuid4
from datetime import datetime, timedelta, timezone

import httpx
import pytest


@pytest.mark.skipif(
    not all(os.getenv(name) for name in ("TEST_TASK_URL","TEST_SUBMISSION_URL","TEST_USER_URL")),
    reason="Requires disposable task and submission services",
)
def test_roles():
    tasks = os.environ["TEST_TASK_URL"] + "/api"
    accounts = os.environ["TEST_USER_URL"] + "/api"
    submissions = os.environ["TEST_SUBMISSION_URL"] + "/api/submissions"
    with httpx.Client(timeout=40) as client:
        def request(method, url, status, token="", body=None):
            headers = {"Cookie": f"kgu_session={token}", "X-Mode": "teacher"}
            response = client.request(method, url, headers=headers, json=body)
            assert response.status_code == status, (method, url, response.status_code, response.text[:150])
            return response

        def login(role):
            response = request("POST", accounts + "/auth/login", 200, body={
                "username": role, "password": role + "123",
            })
            assert response.json()["role"] == role
            assert "httponly" in response.headers["set-cookie"].lower()
            return response.cookies["kgu_session"]

        bank = tasks + "/tasks"
        request("GET", bank, 401)
        request("GET", submissions, 401)
        request("POST", tasks + "/auth/login", 404, body={})
        request("POST", accounts + "/auth/login", 401, body={"username":"teacher", "password":"wrong"})
        teacher, student = login("teacher"), login("student")
        assert request("GET", accounts + "/auth/me", 200, student).json()["user_id"] == "u1"
        admin = login("admin")
        groups, users = accounts + "/groups", accounts + "/users"
        request("GET", bank, 403, admin)
        request("GET", submissions, 403, admin)
        request("GET", users, 403, student)
        request("GET", accounts + "/directory", 403, student)
        request("POST", groups, 403, teacher, {"name":"forbidden"})
        request("PATCH", users + "/a1", 409, admin, {"active":False})
        label = uuid4().hex[:10]
        group = request("POST", groups, 201, admin, {"name":label}).json()
        group_url = groups + "/" + group["group_id"]
        request("POST", groups, 409, admin, {"name":label})
        credentials = {"username":label, "password":"testpass"}
        create = dict(credentials, role="student", full_name="Test", group_id=group["group_id"])
        request("POST", users, 422, admin, dict(create, role="teacher"))
        created = request("POST", users, 201, admin, create).json()
        assert "password_hash" not in created and created["group"] == label
        other = request("POST", accounts + "/auth/login", 200, body=credentials).cookies["kgu_session"]
        target = users + "/" + created["user_id"]
        request("POST", users, 409, admin, create)
        request("DELETE", group_url, 409, admin)
        request("PATCH", target, 403, teacher, {"role":"admin"})
        assert len(request("GET", users+"?group_id="+group["group_id"], 200, admin).json()) == 1
        links = accounts + "/teacher-groups"
        subjects = accounts + "/disciplines"
        directory = accounts + "/directory"
        request("POST", subjects, 403, teacher, {"name":label})
        subject = request("POST", subjects, 201, admin, {"name":label}).json()["discipline_id"]
        request("PATCH", subjects+"/"+subject, 200, admin, {"name":label+"-course"})
        second = dict(username=label+"t", password="teacher-pass")
        teacher2 = request("POST", users, 201, admin, dict(second, role="teacher", full_name="Teacher 2")).json()
        other_teacher = request("POST", accounts + "/auth/login", 200, body=second).cookies["kgu_session"]
        assert not request("GET", directory, 200, other_teacher).json()["groups"]
        assert not request("GET", submissions, 200, other_teacher).json()
        link = dict(teacher_id="t1",group_id=group["group_id"],discipline_id="programming")
        request("POST", links, 403, teacher, link)
        request("POST", links, 422, admin, dict(link,teacher_id="u1"))
        alt = dict(link,teacher_id=teacher2["user_id"],group_id="23-ИСбо-1",discipline_id=subject)
        request("POST", links, 201, admin, alt)
        request("POST", links, 409, admin, alt)
        request("POST", links, 201, admin, dict(link,discipline_id=subject))
        scoped = request("GET", directory+"?discipline_id=programming", 200, teacher).json()
        assert {g["group_id"] for g in scoped["groups"]} == {"23-ИСбо-1"}
        assert created["user_id"] not in {s["user_id"] for s in scoped["students"]}
        draft = dict(title="Echo", description="Echo", topic="IO", difficulty="Easy",
                     test_cases=[dict(input_data="1", expected_output="1", is_public=True),
                                 dict(input_data="2", expected_output="2", is_public=False)])
        request("POST", bank, 403, student, draft)
        request("POST", bank, 403, other_teacher, draft)
        request("POST", bank, 200, other_teacher, dict(draft,discipline_id=subject))
        task = request("POST", bank, 200, teacher, draft).json()
        url = bank + "/" + task["task_id"]
        request("GET", url, 403, other_teacher)
        request("PATCH", url+"/edit", 404, other_teacher, {"title":"Forbidden"})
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
        request("POST", url + "/assignments", 404, teacher, dict(kind="student", target="missing", deadline=due))
        request("POST", url + "/assignments", 404, teacher, dict(kind="student", target=created["user_id"], deadline=due))
        request("POST", url + "/assignments", 404, teacher, dict(kind="group", target=group["group_id"], deadline=due))
        binding = request("POST", links, 201, admin, link).json()
        request("POST", url + "/assignments", 200, teacher, dict(kind="group", target=group["group_id"], deadline=due))
        request("PATCH", group_url, 200, admin, {"name":label+"-renamed"})
        request("GET", url, 200, other)
        request("POST", submissions+"/run", 200, other, dict(payload, stdin="99"))
        request("PATCH", target, 200, admin, {"group_id":None})
        request("GET", url, 403, other)
        request("POST", submissions+"/run", 403, other, dict(payload, stdin="99"))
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
        assert not request("GET", submissions+"?student_id=u1", 200, other_teacher).json()
        request("GET", report, 404, other_teacher)
        request("GET", report+"/integrity", 404, other_teacher)
        journal = submissions + "/journal"
        mine = journal + "/me"

        def my_courses(token=student):
            response = request("GET", mine, 200, token)
            assert response.headers["cache-control"] == "no-store"
            return {(c["discipline_id"], c["teacher_id"]): c for c in response.json()}

        def my_course():
            return my_courses()["programming", "t1"]

        request("GET", mine, 401)
        request("GET", mine, 403, teacher)
        request("GET", mine, 403, admin)
        request("GET", bank + "/journal/me", 403, teacher)
        assert my_courses()[subject, teacher2["user_id"]]["teacher"] == "Teacher 2"
        assert my_courses()[subject, teacher2["user_id"]]["threshold"] is None
        assert my_courses()[subject, teacher2["user_id"]]["eligible"] is None

        def book(method="GET", path="", body=None, token=teacher, status=200, **filters):
            params = dict(group_id="23-ИСбо-1", discipline_id="programming")
            params.update(filters)
            url = str(httpx.URL(journal + path, params=params))
            return request(method, url, status, token, body)

        book(token=student, status=403)
        book(token=admin, status=403)
        book(token=other_teacher, status=403)
        book(discipline_id=subject, status=403)
        page = book().json()
        tid = task["task_id"]
        if not page["revision"]:
            assert page["rows"][0]["eligible"] is None
        rules = dict(mode="credit", accept_solutions=True, threshold=1,
                     limits={tid:1}, revision=page["revision"])
        book("PUT", "/rules", dict(rules, threshold=2), status=422)
        book("PUT", "/rules", rules, status=204)
        book("PUT", "/rules", rules, status=409)
        page = book().json()
        assert page["rows"][0]["eligible"] and page["rows"][0]["total"] == 1
        own = my_course()
        assert own["eligible"] and own["total"] == own["maximum"] == 1
        def grade_for(course):
            return next(g for g in course["grades"] if g["task_id"] == tid)

        assert "rows" not in own and grade_for(own)["cell"] == page["rows"][0]["cells"][tid]
        mark = dict(task_id=tid, student_id="u1", value=0, revision=page["revision"], comment="Нужна доработка")
        book("PUT", "/mark", dict(mark, student_id=created["user_id"]), status=404)
        book("PUT", "/mark", mark, status=204)
        assert not book().json()["rows"][0]["eligible"]
        own = my_course()
        assert not own["eligible"] and grade_for(own)["cell"]["value"] == 0
        assert grade_for(own)["cell"]["manual"]
        assert grade_for(own)["cell"]["comment"] == "Нужна доработка"
        points = dict(rules, mode="points", threshold=7, limits={tid:10}, accept_solutions=False,
                      revision=book().json()["revision"])
        book("PUT", "/rules", points, status=204)
        page = book().json()
        assert page["rows"][0]["cells"][tid]["value"] is None
        assert grade_for(my_course())["cell"]["value"] is None
        assert grade_for(my_course())["cell"]["comment"] is None
        mark.update(revision=page["revision"], value=7, comment="  Ошибка в цикле  ")
        book("PUT", "/mark", dict(mark, comment="x"*2001), status=422)
        book("PUT", "/mark", dict(mark, value=11), status=422)
        book("PUT", "/mark", mark, status=204)
        page = book().json()
        assert page["rows"][0]["eligible"] and page["rows"][0]["total"] == 7
        own = my_course()
        assert own["eligible"] and own["total"] == own["threshold"] == 7 and own["maximum"] == 10
        assert grade_for(own)["limit"] == 10 and grade_for(own)["cell"]["value"] == 7
        assert grade_for(own)["cell"]["comment"] == "Ошибка в цикле"
        for comment in ["  ", "−3 балла\nНе учтён пустой массив"]:
            book("PUT", "/mark", dict(mark, revision=page["revision"], comment=comment), status=204)
            page = book().json()
            assert page["rows"][0]["cells"][tid]["comment"] == (comment.strip() or None)
            assert grade_for(my_course())["cell"]["comment"] == (comment.strip() or None)
            assert my_course()["total"] == 7
        # A classmate must not see u1's individual assignment, even by supplying its owner.
        request("PATCH", target, 200, admin, {"group_id":"23-ИСбо-1"})
        classmate = request("GET", mine + "?student_id=u1", 200, other).json()
        assert all(g["task_id"] != tid for c in classmate for g in c["grades"])
        assert all(c["total"] == 0 for c in classmate)
        assert "пустой массив" not in str(classmate)
        request("PATCH", target, 200, admin, {"group_id":group["group_id"]})
        foreign = request("GET", mine + "?student_id=u1&group_id=23-ИСбо-1", 200, other).json()
        assert all(c["threshold"] is None and c["total"] == 0 for c in foreign)
        assert all(g["cell"] is None or not g["cell"]["attempts"] for c in foreign for g in c["grades"])
        book("PUT", "/rules", dict(points, revision=page["revision"], limits={tid:5}, threshold=5), status=409)
        assert book(group_id=group["group_id"]).json()["threshold"] is None
        shared = request("POST", links, 201, admin,
                         dict(alt, discipline_id="programming")).json()
        assert book(token=other_teacher).json()["rows"][0]["cells"] == {}
        book("PUT", "/rules", dict(rules, revision=0), token=other_teacher, status=404)
        book("PUT", "/mark", mark, token=other_teacher, status=404)
        other_task = request("POST", bank, 200, other_teacher, draft).json()["task_id"]
        book("PUT", "/rules", dict(rules, revision=0, limits={other_task:1}),
             token=other_teacher, status=204)
        book("PUT", "/mark", dict(mark, revision=1, task_id=other_task, value=1),
             token=other_teacher, status=204)
        separate = book(token=other_teacher).json()
        assert separate["mode"] == "credit" and separate["rows"][0]["total"] == 1
        courses = my_courses()
        assert courses["programming", "t1"]["total"] == 7
        assert courses["programming", teacher2["user_id"]]["total"] == 1
        assert book().json() == page
        request("DELETE", links + "/" + shared["id"], 204, admin)
        assert ("programming", teacher2["user_id"]) not in my_courses()
        book("PUT", "/mark", dict(mark, revision=page["revision"], value=None), status=204)
        assert grade_for(my_course())["cell"]["comment"] is None
        assert book().json()["rows"][0]["total"] == 0
        # Revocation must apply to the existing session even if t1 still teaches programming elsewhere.
        original = dict(link, group_id="23-ИСбо-1")
        original_id = next(row["id"] for row in request("GET", links, 200, admin).json()
                           if all(row[k] == v for k, v in original.items()))
        request("DELETE", links + "/" + original_id, 204, admin)
        try:
            book(status=403)
            assert ("programming", "t1") not in my_courses()
            book("PUT", "/mark", mark, status=403)
            assert not request("GET", submissions + "?student_id=u1", 200, teacher).json()
            request("GET", report, 404, teacher)
            request("GET", report + "/integrity", 404, teacher)
            roster = request("GET", directory, 200, teacher).json()
            assert "u1" not in {s["user_id"] for s in roster["students"]}
            request("GET", url, 403, student)
        finally:
            request("POST", links, 201, admin, original)
        request("PATCH", users+"/u1", 200, admin, {"group_id":group["group_id"]})
        assert my_course()["threshold"] is None and my_course()["total"] == 0
        assert not book().json()["rows"]
        request("GET", report, 404, teacher)
        request("GET", report+"/integrity", 404, teacher)
        request("GET", report, 200, student)
        request("PATCH", users+"/u1", 200, admin, {"group_id":"23-ИСбо-1"})
        request("GET", report, 200, teacher)
        request("POST", report + "/appeal", 403, teacher, {"comment":"test"})
        request("POST", report + "/appeal", 200, student, {"comment":"test"})
        request("GET", report, 404, other)
        assert request("GET", submissions+"?student_id=u1", 200, other).json() == []
        request("PATCH", target, 200, admin, {"active":False})
        request("GET", submissions, 401, other)
        request("POST", accounts + "/auth/login", 401, body=credentials)
        request("PATCH", target, 200, admin, {"active":True, "password":"updated123"})
        request("POST", accounts + "/auth/login", 401, body=credentials)
        new = request("POST", accounts + "/auth/login", 200, body=dict(credentials,password="updated123"))
        request("PATCH", target, 200, admin, {"role":"teacher"})
        request("GET", bank, 401, new.cookies["kgu_session"])
        request("DELETE", group_url, 409, admin)
        request("DELETE", links+"/"+binding["id"], 204, admin)
        for row in request("GET", links, 200, admin).json():
            if row["group_id"] == group["group_id"]:
                request("DELETE", links+"/"+row["id"], 204, admin)
        assert group["group_id"] not in [g["group_id"] for g in request("GET", directory, 200, teacher).json()["groups"]]
        request("DELETE", group_url, 204, admin)
        request("POST", accounts + "/auth/logout", 204, admin)
        request("POST", accounts + "/auth/logout", 204, student)
        request("GET", report, 401, student)
        request("GET", bank, 401, student)
        request("POST", accounts + "/auth/logout", 204, teacher)
        request("GET", report + "/integrity", 401, teacher)
