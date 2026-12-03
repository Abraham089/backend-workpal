from tkinter.tix import STATUS

from fastapi import HTTPException,status
from .models import TaskCreate, Tasks, TaskUpdate, TaskStatus
from .task_repository import TaskRepository
from ..auth.service import (
    has_global_content_access,
    require_project_access,
    participant,
)
from ..users.service import UserService


class TaskService:
    def __init__(self, repo: TaskRepository):
        self.repo = repo

    def read_all_task(
        self,
        current_user,
        *,
        project_id=None,
        user_id=None,
        skill_ids=(),
        status=None,
        offset=0,
        limit=20,
        task_ids=None,
    ) -> list[Tasks]:
        privileged = has_global_content_access(current_user)
        if not 1 <= limit <= 100 or offset < 0 or len(skill_ids) > 50:
            raise HTTPException(status_code=  , "Paginación/filtro inválido")
        if project_id is not None:
            require_project_access(self.repo.db, current_user, project_id)
        if (
            user_id is not None
            and user_id != current_user.id
            and project_id is None
            and not privileged
        ):
            raise HTTPException(403, "Indica un proyecto autorizado para otro usuario")
        if task_ids is not None and (
            len(task_ids) > 100 or any(i <= 0 for i in task_ids)
        ):
            raise HTTPException(422, "IDs inválidos")
        statement = self.repo.build_statement(
            current_user.id,
            privileged,
            project_id=project_id,
            user_id=user_id,
            skill_ids=skill_ids,
            status=TaskStatus(status).value if status is not None else None,
            offset=offset,
            limit=limit,
        )
        if task_ids is not None:
            return self.repo.get_by_ids(task_ids, statement)
        return self.repo.list_all(statement)

    def read_all_tasks(self, current_user, **filters) -> list[Tasks]:
        return self.read_all_task(current_user, **filters)

    def read_task_by_id(self, task_id: int, current_user) -> Tasks | None:
        has_global_content_access(current_user)
        task = self.repo.get_by_id(task_id)
        if task is not None:
            require_project_access(self.repo.db, current_user, task.project_id)
        return task

    def read_tasks_by_ids(
        self, task_ids: list[int], current_user, **filters
    ) -> list[Tasks]:
        return self.read_all_task(current_user, task_ids=task_ids, **filters)

    def read_tasks_by_project(
        self, project_id: int, current_user, **filters
    ) -> list[Tasks]:
        return self.read_all_task(current_user, project_id=project_id, **filters)

    def read_tasks_by_user(self, user_id: int, current_user, **filters) -> list[Tasks]:
        return self.read_all_task(current_user, user_id=user_id, **filters)

    def create_task(self, data: TaskCreate, current_user, *, project_id=None) -> Tasks:
        if (
            project_id is not None
            and data.project_id is not None
            and data.project_id != project_id
        ):
            raise HTTPException(422, "Proyecto del body y de la URL no coinciden")
        project_id = project_id if project_id is not None else data.project_id
        if project_id is None:
            raise HTTPException(422, "project_id requerido")
        project = require_project_access(
            self.repo.db, current_user, project_id, "manage"
        )
        user = UserService().read_user_by_id(data.user_id, self.repo.db)
        if user is None or not user.is_active or not participant(self.repo.db, project, user.id):
            raise HTTPException(422, "Responsable activo y participante requerido")
        if data.end_date > project.ending_date:
            raise HTTPException(422, "La tarea excede el fin del proyecto")
        skill_ids = set(data.skill_ids)
        if any(i <= 0 for i in skill_ids) or self.repo.existing_skill_ids(skill_ids) != skill_ids:
            raise HTTPException(422, "Alguna habilidad no existe")
        task = Tasks(
            **data.model_dump(exclude={"skill_ids", "status", "project_id"}),
            status=data.status.value,
            project_id=project_id,
        )
        try:
            self.repo.save(task, commit=False)
            self.repo.replace_skills(task.id, data.skill_ids)
            self.repo.db.commit()
        except Exception:
            self.repo.db.rollback()
            raise
        self.repo.db.refresh(task)
        return task

    def update_task(self, task_id: int, data: TaskUpdate, current_user) -> Tasks | None:
        task = self.read_task_by_id(task_id, current_user)
        if task is None:
            return None
        project = require_project_access(
            self.repo.db, current_user, task.project_id, "manage"
        )
        changes = data.model_dump(exclude_unset=True)
        ids = changes.pop("skill_ids", None)
        if "status" in changes:
            changes["status"] = changes["status"].value
        user_id = changes.get("user_id", task.user_id)
        user = UserService().read_user_by_id(user_id, self.repo.db)
        if user is None or not user.is_active or not participant(self.repo.db, project, user.id):
            raise HTTPException(422, "Responsable activo y participante requerido")
        if changes.get("end_date", task.end_date) > project.ending_date:
            raise HTTPException(422, "La tarea excede el fin del proyecto")
        if ids is not None:
            skill_ids = set(ids)
            if any(i <= 0 for i in skill_ids) or self.repo.existing_skill_ids(skill_ids) != skill_ids:
                raise HTTPException(422, "Alguna habilidad no existe")
        try:
            task.sqlmodel_update(changes)
            self.repo.save(task, commit=False)
            if ids is not None:
                self.repo.replace_skills(task.id, ids)
            self.repo.db.commit()
        except Exception:
            self.repo.db.rollback()
            raise
        self.repo.db.refresh(task)
        return task

    def delete_task(self, task_id: int, current_user) -> int | None:
        task = self.read_task_by_id(task_id, current_user)
        if task is None:
            return None
        require_project_access(self.repo.db, current_user, task.project_id, "delete")
        deleted_id = task.id
        try:
            self.repo.delete(task, commit=False)
            self.repo.db.commit()
        except Exception:
            self.repo.db.rollback()
            raise
        return deleted_id