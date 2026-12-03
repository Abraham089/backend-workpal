from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlmodel import Session
from backend_workpal.database.database import get_session
from ..auth.service import get_current_user
from ..users.models import UserResponse
from .comments_models import CommentCreate, CommentResponse
from .comments_repository import CommentRepository
from .comments_service import CommentService

router = APIRouter(prefix="/comments", tags=["comments"])


def get_comment_service(
    session: Annotated[Session, Depends(get_session)],
) -> CommentService:
    return CommentService(CommentRepository(session))


CurrentUser = Annotated[UserResponse, Depends(get_current_user)]
Service = Annotated[CommentService, Depends(get_comment_service)]


@router.get("/", response_model=list[CommentResponse])
def get_comments(
    current_user: CurrentUser,
    service: Service,
    project_id: int | None = None,
    task_id: int | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    return service.read_comments(
        current_user, project_id=project_id, task_id=task_id, offset=offset, limit=limit
    )


@router.post("/", response_model=CommentResponse, status_code=201)
def post_comment(
    body: CommentCreate,
    current_user: CurrentUser,
    service: Service,
    project_id: int | None = None,
    task_id: int | None = None,
):
    return service.create_comment(
        body, current_user, project_id=project_id, task_id=task_id
    )
