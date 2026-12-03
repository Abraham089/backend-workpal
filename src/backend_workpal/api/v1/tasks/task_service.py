from fastapi import HTTPException, status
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
        task_status=None,
        offset=0,
        limit=20,
        task_ids=None,
    ) -> list[Tasks]:
        privileged = has_global_content_access(current_user)

        invalid_page = limit < 1 or limit > 100 or offset < 0
        too_many_skills = len(skill_ids) > 50

        if invalid_page or too_many_skills:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Paginación/filtro inválido",
            )

        if project_id is not None:
            require_project_access(self.repo.db, current_user, project_id)

        another_user = user_id is not None and user_id != current_user.id

        if another_user and project_id is None and not privileged:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Indica un proyecto autorizado para otro usuario",
            )

        if task_ids is not None:
            invalid_ids = any(task_id <= 0 for task_id in task_ids)

            if len(task_ids) > 100 or invalid_ids:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="IDs inválidos",
                )

        if task_status is not None:
            task_status = TaskStatus(task_status).value

        statement = self.repo.build_statement(
            current_user.id,
            privileged,
            project_id=project_id,
            user_id=user_id,
            skill_ids=skill_ids,
            status=task_status,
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

        if task is None:
            return None

        require_project_access(self.repo.db, current_user, task.project_id)

        return task

    def read_tasks_by_ids(
        self, task_ids: list[int], current_user, **filters
    ) -> list[Tasks]:
        return self.read_all_task(
            current_user,
            task_ids=task_ids,
            **filters,
        )

    def read_tasks_by_project(
        self, project_id: int, current_user, **filters
    ) -> list[Tasks]:
        return self.read_all_task(
            current_user,
            project_id=project_id,
            **filters,
        )

    def read_tasks_by_user(self, user_id: int, current_user, **filters) -> list[Tasks]:
        return self.read_all_task(
            current_user,
            user_id=user_id,
            **filters,
        )

    def create_task(self, data: TaskCreate, current_user, *, project_id=None) -> Tasks:
        if (
            project_id is not None
            and data.project_id is not None
            and project_id != data.project_id
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Proyecto del body y de la URL no coinciden",
            )

        if project_id is None:
            project_id = data.project_id

        if project_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="project_id requerido",
            )

        project = require_project_access(
            self.repo.db,
            current_user,
            project_id,
            "manage",
        )

        user = UserService().read_user_by_id(data.user_id, self.repo.db)

        if (
            user is None
            or not user.is_active
            or not participant(self.repo.db, project, user.id)
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Responsable activo y participante requerido",
            )

        if data.end_date > project.ending_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="La tarea excede el fin del proyecto",
            )

        skill_ids = set(data.skill_ids)
        invalid_ids = any(skill_id <= 0 for skill_id in skill_ids)

        if invalid_ids or self.repo.existing_skill_ids(skill_ids) != skill_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Alguna habilidad no existe",
            )

        task = Tasks(
            name=data.name,
            description=data.description,
            status=data.status.value,
            end_date=data.end_date,
            user_id=data.user_id,
            project_id=project_id,
        )

        return self.repo.save(task, skill_ids=data.skill_ids)

    def update_task(self, task_id: int, data: TaskUpdate, current_user) -> Tasks | None:
        task = self.read_task_by_id(task_id, current_user)

        if task is None:
            return None

        project = require_project_access(
            self.repo.db,
            current_user,
            task.project_id,
            "manage",
        )

        changes = data.model_dump(exclude_unset=True)
        new_skill_ids = changes.pop("skill_ids", None)

        if "status" in changes:
            changes["status"] = changes["status"].value

        user_id = changes.get("user_id", task.user_id)
        end_date = changes.get("end_date", task.end_date)

        user = UserService().read_user_by_id(user_id, self.repo.db)

        if (
            user is None
            or not user.is_active
            or not participant(self.repo.db, project, user.id)
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Responsable activo y participante requerido",
            )

        if end_date > project.ending_date:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="La tarea excede el fin del proyecto",
            )

        if new_skill_ids is not None:
            skill_ids = set(new_skill_ids)
            invalid_ids = any(skill_id <= 0 for skill_id in skill_ids)

            if invalid_ids or self.repo.existing_skill_ids(skill_ids) != skill_ids:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Alguna habilidad no existe",
                )

        return self.repo.save(
            task,
            changes=changes,
            skill_ids=new_skill_ids,
        )

    def delete_task(self, task_id: int, current_user) -> int | None:
        task = self.read_task_by_id(task_id, current_user)

        if task is None:
            return None

        require_project_access(
            self.repo.db,
            current_user,
            task.project_id,
            "delete",
        )

        deleted_id = task.id
        self.repo.delete(task)

        return deleted_id
