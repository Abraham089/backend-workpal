from fastapi import Depends, HTTPException, status, Cookie
from sqlmodel import Session, select
from sqlalchemy.orm import joinedload
import urllib.parse
import jwt
from jwt.exceptions import InvalidTokenError
from typing import Annotated
from datetime import timedelta, datetime, timezone
from backend_workpal.core.security import verify_password, DUMMY_HASH
from backend_workpal.core.config import settings
from .models import TokenData
from ..users.service import UserService
from ..users.models import UserResponse
from ..project_members.models import ProjectMembers
from ..institution_with_user.models import InstitutionWithUser, InstitutionalRole
from backend_workpal.database.database import get_session

user_service = UserService()


def authenticate_user(username: str, password: str, session: Session):
    user = user_service.read_user_by_username(username, session)
    if not user:
        verify_password(password, DUMMY_HASH)
        return False
    correct_password = verify_password(password, user.password_hash)
    if not correct_password:
        return False
    return user


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expires_delta = expires_delta if expires_delta else timedelta(minutes=15)
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def get_current_user(
    session: Annotated[Session, Depends(get_session)],
    access_token: Annotated[str | None, Cookie()] = None,
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate crerdentials",
    )
    if not access_token:
        raise credentials_exception
    try:
        raw_token = urllib.parse.unquote(access_token)
        cleaned_token = raw_token.strip(" \"'")
        token_type, token = cleaned_token.split(" ")
        if token_type.lower() != "bearer":
            raise credentials_exception
    except ValueError:
        raise credentials_exception
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception
    user = user_service.read_user_by_username(token_data.username, session)
    if user is None:
        raise credentials_exception
    return user


def get_admin_user(current_user: Annotated[UserResponse, Depends(get_current_user)]):
    if current_user.role.name.lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user dont have rights to do this action",
        )
    return current_user


def get_current_project_member_user(
    session: Annotated[Session, Depends(get_session)],
    current_user: Annotated[UserResponse, Depends(get_current_user)],
    project_id: int,
):
    statement = (
        select(ProjectMembers)
        .options(joinedload(ProjectMembers.user), joinedload(ProjectMembers.project))
        .where(
            ProjectMembers.user_id == current_user.id,
            ProjectMembers.project_id == project_id,
        )
    )
    user_member = session.exec(statement).first()

    if not user_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This user is not in a project",
        )

    return user_member


def get_add_member_user(
    current_member: Annotated[ProjectMembers, Depends(get_current_project_member_user)],
):
    if not current_member.can_invite_members:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user dont have rights to add users",
        )
    return current_member


def require_institutional_roles(
    allowed_roles: set[InstitutionalRole],
    allow_global_admin: bool = False,
):
    def dependency(
        current_user: Annotated[UserResponse, Depends(get_current_user)],
        institution_id: int,
        session: Annotated[Session, Depends(get_session)],
    ) -> InstitutionWithUser | UserResponse:
        if allow_global_admin and current_user.role.name.lower() == "admin":
            return current_user

        statement = (
            select(InstitutionWithUser)
            .options(
                joinedload(InstitutionWithUser.user),
                joinedload(InstitutionWithUser.institution),
            )
            .where(
                InstitutionWithUser.user_id == current_user.id,
                InstitutionWithUser.institution_id == institution_id,
                InstitutionWithUser.active.is_(True),
            )
        )

        institutional_member = session.exec(statement).unique().first()

        if not institutional_member:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Active user {current_user.id} not found in institution {institution_id}",
            )

        if (
            allowed_roles
            and institutional_member.institutional_role not in allowed_roles
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This user does not have the required institutional rights",
            )

        return institutional_member

    return dependency


get_institutional_user = require_institutional_roles(set(), allow_global_admin=True)

get_updatable_institution_user = require_institutional_roles(
    {InstitutionalRole.ADMIN, InstitutionalRole.MAJOR},
    allow_global_admin=True,
)


def ensure_active_user(current_user):
    if not current_user.is_active:
        raise HTTPException(403, "Usuario inactivo")


def has_global_content_access(current_user):
    ensure_active_user(current_user)
    return current_user.role.name.lower() == "admin"


def participant(session: Session, project, user_id: int):
    if user_id in (project.created_by_id, project.supervisor_user_id):
        return True
    return (
        session.exec(
            select(ProjectMembers).where(
                ProjectMembers.project_id == project.id,
                ProjectMembers.user_id == user_id,
            )
        ).first()
        is not None
    )


def require_project_access(
    session: Session, current_user, project_id: int, action="read"
):
    from ..projects.models import Projects

    privileged = has_global_content_access(current_user)
    project = session.get(Projects, project_id)
    if project is None:
        raise HTTPException(404, "Proyecto no disponible")
    if privileged or current_user.id in (
        project.created_by_id,
        project.supervisor_user_id,
    ):
        return project
    member = session.exec(
        select(ProjectMembers).where(
            ProjectMembers.project_id == project_id,
            ProjectMembers.user_id == current_user.id,
        )
    ).first()
    if member is None:
        raise HTTPException(403, "Sin acceso al proyecto")
    allowed = {
        "read": True,
        "manage": member.is_leader or member.can_manage_tasks,
        "delete": member.is_leader or member.can_delete_tasks,
    }
    if not allowed.get(action, False):
        raise HTTPException(403, "Sin permiso para esta acción")
    return project
