from datetime import date, timedelta

import pytest
from sqlmodel import select
from backend_workpal.api.v1.tasks.models import Tasks
from backend_workpal.api.v1.tasks.task_repository import TaskRepository

from backend_workpal.api.v1.auth.service import get_current_user
from backend_workpal.api.v1.projects.models import Projects
from backend_workpal.api.v1.project_members.models import ProjectMembers
from backend_workpal.api.v1.roles.models import Roles
from backend_workpal.api.v1.users.models import Users
from backend_workpal.main import app


def test_task_comments_and_project_permissions(client, session, monkeypatch):
    role = Roles(name="member")
    session.add(role)
    session.flush()
    users = [
        Users(
            name="Test",
            last_name="User",
            username=f"user{i}",
            mail=f"user{i}@example.com",
            password_hash="unused",
            role_id=role.id,
        )
        for i in range(3)
    ]
    session.add_all(users)
    session.flush()
    project = Projects(
        name="Test project",
        description="Test",
        img="test",
        status="Active",
        created_by_id=users[0].id,
        ending_date=date.today() + timedelta(days=30),
    )
    session.add(project)
    session.flush()
    session.add(
        ProjectMembers(
            project_id=project.id,
            user_id=users[1].id,
            can_manage_tasks=False,
            can_delete_tasks=False,
        )
    )
    session.commit()
    app.dependency_overrides[get_current_user] = lambda: users[0]
    body = dict(
        name="Task",
        description="Test",
        user_id=users[1].id,
        end_date=date.today().isoformat(),
    )
    for invalid in (
        {"user_id": users[2].id},
        {"end_date": (project.ending_date + timedelta(days=1)).isoformat()},
        {"skill_ids": [999]},
    ):
        assert (
            client.post(
                f"/v1/projects/{project.id}/tasks", json=body | invalid
            ).status_code
            == 422
        )

    def fail_skill_save(*args, **kwargs):
        raise RuntimeError("Skill save failed")

    with monkeypatch.context() as patch:
        patch.setattr(TaskRepository, "replace_skills", fail_skill_save)
        with pytest.raises(RuntimeError, match="Skill save failed"):
            client.post(f"/v1/projects/{project.id}/tasks", json=body)
    assert session.exec(select(Tasks)).all() == []

    response = client.post(f"/v1/projects/{project.id}/tasks", json=body)
    assert response.status_code == 201, response.text
    task_id = response.json()["id"]
    assert response.json()["status"] == "Todo"
    with monkeypatch.context() as patch:
        patch.setattr(TaskRepository, "replace_skills", fail_skill_save)
        with pytest.raises(RuntimeError, match="Skill save failed"):
            client.patch(
                f"/v1/tasks/{task_id}", json={"name": "Rollback", "skill_ids": []}
            )
    assert client.get(f"/v1/tasks/{task_id}").json()["name"] == "Task"

    assert client.get("/v1/tasks/").json()[0]["id"] == task_id
    assert client.get(f"/v1/tasks/by-ids?ids={task_id}").json()[0]["id"] == task_id
    assert client.get("/v1/tasks/by-ids?ids=0").status_code == 422
    assert client.get(f"/v1/projects/{project.id}/tasks").json()[0]["id"] == task_id
    for invalid in (
        {"user_id": users[2].id},
        {"end_date": (project.ending_date + timedelta(days=1)).isoformat()},
        {"skill_ids": [999]},
    ):
        assert client.patch(f"/v1/tasks/{task_id}", json=invalid).status_code == 422
    assert (
        client.patch(f"/v1/tasks/{task_id}", json={"status": "Done"}).status_code == 202
    )
    assert (
        client.patch(f"/v1/tasks/{task_id}", json={"status": None}).status_code == 422
    )
    response = client.post(f"/v1/tasks/{task_id}/comments", json={"content": "Hello"})
    assert response.status_code == 201, response.text
    assert client.get(f"/v1/tasks/{task_id}/comments").json()[0]["content"] == "Hello"
    assert client.get("/v1/comments/").status_code == 422
    for query, expected in (
        ("", 422),
        (f"?project_id={project.id}&task_id={task_id}", 422),
        ("?task_id=99999", 404),
        ("?project_id=99999", 404),
    ):
        assert client.get(f"/v1/comments/{query}").status_code == expected
        assert (
            client.post(f"/v1/comments/{query}", json={"content": "Test"}).status_code
            == expected
        )
    response = client.post(
        f"/v1/comments/?project_id={project.id}", json={"content": "Project"}
    )
    assert response.status_code == 201
    assert (
        client.get(f"/v1/comments/?project_id={project.id}").json()[0]["content"]
        == "Project"
    )

    app.dependency_overrides[get_current_user] = lambda: users[1]
    assert client.get(f"/v1/tasks/{task_id}").status_code == 202
    assert (
        client.patch(f"/v1/tasks/{task_id}", json={"name": "Denied"}).status_code == 403
    )
    assert client.delete(f"/v1/tasks/{task_id}").status_code == 403
    app.dependency_overrides[get_current_user] = lambda: users[2]
    assert client.get("/v1/tasks/").json() == []
    assert client.get(f"/v1/tasks/{task_id}/comments").status_code == 403
    assert (
        client.post(
            f"/v1/tasks/{task_id}/comments", json={"content": "Denied"}
        ).status_code
        == 403
    )
    assert client.get(f"/v1/comments/?project_id={project.id}").status_code == 403
    assert (
        client.post(
            f"/v1/comments/?project_id={project.id}", json={"content": "Denied"}
        ).status_code
        == 403
    )

    app.dependency_overrides[get_current_user] = lambda: users[0]
    users[0].is_active = False
    assert client.get("/v1/tasks/").status_code == 403
    users[0].is_active = True
    assert client.delete(f"/v1/tasks/{task_id}").status_code == 200
