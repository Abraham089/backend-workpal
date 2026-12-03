from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session
from starlette import status

from backend_workpal.database.database import get_session

from ..auth.service import get_current_user
from ..comments.comments_models import CommentCreate, CommentResponse
from ..comments.comments_router import get_comment_service
from ..comments.comments_service import CommentService
from ..users.models import UserResponse
from .models import TaskCreate, TaskResponse, TaskStatus, TaskUpdate
from .task_repository import TaskRepository
from .task_service import TaskService


def get_task_service(session: Annotated[Session, Depends(get_session)]) -> TaskService:
    return TaskService(TaskRepository(session))


CommentManager = Annotated[CommentService, Depends(get_comment_service)]
CurrentUser = Annotated[UserResponse, Depends(get_current_user)]
Service = Annotated[TaskService, Depends(get_task_service)]

router = APIRouter(
    prefix="/tasks", tags=["tasks"], responses={404: {"description": "not found"}}
)


@router.get(
    "/", response_model=list[TaskResponse], status_code=status.HTTP_202_ACCEPTED
)
def get_all_tasks(
    current_user: CurrentUser,
    service: Service,
    project_id: int | None = None,
    user_id: int | None = None,
    status: TaskStatus | None = None,
    skill_ids: Annotated[list[int] | None, Query()] = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    return service.read_all_task(
        current_user,
        project_id=project_id,
        user_id=user_id,
        task_status=status,
        skill_ids=skill_ids or (),
        offset=offset,
        limit=limit,
    )


@router.get(
    "/by-ids", response_model=list[TaskResponse], status_code=status.HTTP_202_ACCEPTED
)
def get_tasks_by_ids(
    current_user: CurrentUser, service: Service, ids: Annotated[list[int], Query()]
):

    return service.read_tasks_by_ids(ids, current_user)


@router.get("/{task_id}", response_model=TaskResponse, status_code=status.HTTP_202_ACCEPTED)
def get_task_by_id(task_id: int, current_user: CurrentUser, service: Service):

    task = service.read_task_by_id(task_id, current_user)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no disponible"
        )
    return task


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(new_task_data: TaskCreate, current_user: CurrentUser, service: Service):

    return service.create_task(new_task_data, current_user)


@router.put(
    "/{task_id}", response_model=TaskResponse, status_code=status.HTTP_202_ACCEPTED
)
def update_task(
    task_id: int, updated_task: TaskUpdate, current_user: CurrentUser, service: Service
):

    task = service.update_task(task_id, updated_task, current_user)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no disponible"
        )
    return task


@router.patch(
    "/{task_id}", response_model=TaskResponse, status_code=status.HTTP_202_ACCEPTED
)
def put_task(
    task_id: int, updated_task: TaskUpdate, current_user: CurrentUser, service: Service
):
    task = service.update_task(task_id, updated_task, current_user)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Tarea no disponible"
        )
    return task


@router.delete("/{task_id}", status_code=200)
def delete_task(task_id: int, current_user: CurrentUser, service: Service):
    deleted = service.delete_task(task_id, current_user)
    if deleted is None:
        raise HTTPException(404, "Tarea no disponible")
    return deleted


@router.post("/{task_id}/comments", response_model=CommentResponse, status_code=201)
def create_task_comment(
    task_id: int,
    body: CommentCreate,
    current_user: CurrentUser,
    service: CommentManager,
):
    return service.create_comment(body, current_user, task_id=task_id)


@router.get("/{task_id}/comments", response_model=list[CommentResponse])
def get_task_comments(
    task_id: int,
    current_user: CurrentUser,
    service: CommentManager,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    return service.read_comments(
        current_user, task_id=task_id, offset=offset, limit=limit
    )
