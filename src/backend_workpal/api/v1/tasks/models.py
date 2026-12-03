from pydantic import model_validator
from enum import Enum
from sqlmodel import SQLModel, Relationship, Field, String
from typing import TYPE_CHECKING, Optional, List
from ..task_with_skill.models import TaskWithSkill
from datetime import date


if TYPE_CHECKING:
    from ..projects.models import Projects
    from ..users.models import Users
    from ..skills.models import Skills
    from ..comments.comments_models import Comments


class TaskStatus(str, Enum):
    TODO = "Todo"
    IN_PROGRESS = "InProgress"
    DONE = "Done"


class TasksBase(SQLModel):
    name: str = Field(max_length=40, sa_type=String(40))
    description: str = Field(max_length=200, sa_type=String(200))
    status: str = Field(max_length=15, sa_type=String(15))
    end_date: date


class TaskCreate(TasksBase):
    model_config = {"extra": "forbid"}
    name: str = Field(min_length=1, max_length=40)
    description: str = Field(min_length=1, max_length=200)
    status: TaskStatus = TaskStatus.TODO
    project_id: int | None = Field(default=None, gt=0)
    user_id: int = Field(gt=0)
    skill_ids: list[int] = Field(default_factory=list, max_length=50)


class TaskUpdate(SQLModel):
    model_config = {"extra": "forbid"}
    name: Optional[str] = Field(default=None, min_length=1, max_length=40)
    description: Optional[str] = Field(default=None, min_length=1, max_length=200)
    status: Optional[TaskStatus] = None
    end_date: Optional[date] = None
    user_id: Optional[int] = Field(default=None, gt=0)
    skill_ids: Optional[list[int]] = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def no_explicit_null(self):
        if any(getattr(self, name) is None for name in self.model_fields_set):
            raise ValueError("No se admite null explícito en campos de tarea")
        return self


class TaskResponse(TasksBase):
    id: int
    project_id: int
    user_id: int


class Tasks(TasksBase, table=True):
    id: int = Field(default=None, primary_key=True)

    project_id: int = Field(foreign_key="projects.id", ondelete="CASCADE", index=True)
    project: "Projects" = Relationship(back_populates="tasks")

    user_id: int = Field(foreign_key="users.id", index=True)
    assigned_user: Optional["Users"] = Relationship(back_populates="tasks")

    skills: List["Skills"] = Relationship(
        back_populates="tasks", link_model=TaskWithSkill
    )

    comments: List["Comments"] = Relationship(back_populates="task")
