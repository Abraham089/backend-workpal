from fastapi import APIRouter
from .auth.routers import router as auth_router
from .users.routers import router as user_router
from .skills.routers import router as skill_router
from .roles.routers import router as role_router
from .projects.routers import router as project_router
from .institutions.routers import router as institution_router


api_router = APIRouter(
  prefix="/v1"
)

api_router.include_router(auth_router)
api_router.include_router(user_router)
api_router.include_router(skill_router)
api_router.include_router(role_router)
api_router.include_router(project_router)
api_router.include_router(institution_router)

from .tasks.task_router import router as task_router
from .comments.comments_router import router as comment_router

api_router.include_router(task_router)
api_router.include_router(comment_router)
