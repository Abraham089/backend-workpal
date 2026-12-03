from fastapi import HTTPException, status
from .comments_models import Comments, CommentCreate
from .comments_repository import CommentRepository
from ..auth.service import ensure_active_user, require_project_access
from ..tasks.task_repository import TaskRepository
from ..tasks.task_service import TaskService


class CommentService:
    def __init__(self, repo: CommentRepository):
        self.repo = repo

    def read_comments(
        self, current_user, *, project_id=None, task_id=None, offset=0, limit=20
    ):
        if offset < 0 or not 1 <= limit <= 100:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Paginación inválida",
            )

        ensure_active_user(current_user)

        if (project_id is None) == (task_id is None):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Indica exactamente un destino",
            )

        if task_id is not None:
            task_service = TaskService(TaskRepository(self.repo.db))
            task = task_service.read_task_by_id(task_id, current_user)

            if task is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no disponible"
                )
        else:
            require_project_access(self.repo.db, current_user, project_id)

        return self.repo.list_by_target(
            project_id=project_id, task_id=task_id, offset=offset, limit=limit
        )

    def create_comment(
        self, data: CommentCreate, current_user, *, project_id=None, task_id=None
    ):
        ensure_active_user(current_user)

        if (project_id is None) == (task_id is None):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Indica exactamente un destino",
            )

        if task_id is not None:
            task_service = TaskService(TaskRepository(self.repo.db))
            task = task_service.read_task_by_id(task_id, current_user)

            if task is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no disponible"
                )
        else:
            require_project_access(self.repo.db, current_user, project_id)

        comment = Comments(
            content=data.content,
            author_id=current_user.id,
            project_id=project_id,
            task_id=task_id,
        )

        try:
            self.repo.save(comment, commit=False)
            self.repo.db.commit()
        except Exception:
            self.repo.db.rollback()
            raise

        self.repo.db.refresh(comment)
        return comment
