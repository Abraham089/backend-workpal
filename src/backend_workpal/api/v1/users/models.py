from sqlmodel import SQLModel, Field, Relationship, String
from typing import TYPE_CHECKING, List
from pydantic import EmailStr
from ..roles.models import RolesResponse
from ..institution_with_user.models import InstitutionWithUser, UserInstitutionMembershipResponse
from ..institution_with_user.models import InstitutionWithUser

if TYPE_CHECKING:
  from ..roles.models import Roles
  from ..projects.models import Projects, ProjectSummary
  from ..tasks.models import Tasks
  from ..project_members.models import ProjectMembers, ProjectMemberResponse
  from ..comments.comments_models import Comments
  from ..institutions.models import Institutions
  from ..project_join_requests.models import ProjectJoinRequests

class UsersBase(SQLModel):
  enrollment: str | None = Field(default=None, unique=True)
  name: str = Field(max_length=50, sa_type=String(50))
  last_name: str = Field(max_length=50, sa_type=String(50))
  username: str = Field(unique=True, max_length=30, sa_type=String(30))
  mail: EmailStr = Field(unique=True, max_length=50, sa_type=String(50))
  is_active: bool = True

class UserResponse(UsersBase):
  id: int
  role: RolesResponse
  created_projects: List["ProjectSummary"]
  project_memberships: List["ProjectMemberResponse"]
  institutions: List[UserInstitutionMembershipResponse]

class UserSummary(UsersBase):
  id: int

class UserCreate(UsersBase):
  password: str
  role_id: int

class Users(UsersBase, table=True):
  id: int = Field(default=None, primary_key=True)
  password_hash: str

  role_id: int = Field(foreign_key="roles.id")
  role: "Roles" = Relationship(back_populates="users")

  project_memberships: List["ProjectMembers"] = Relationship(back_populates="user")

  created_projects: List["Projects"] = Relationship(
    back_populates="created_by",
    sa_relationship_kwargs={"foreign_keys": "Projects.created_by_id"}
    )

  supervised_projects: List["Projects"] = Relationship(
    back_populates="supervisor_user",
    sa_relationship_kwargs={"foreign_keys": "Projects.supervisor_user_id"}
    )

  tasks: List["Tasks"] = Relationship(back_populates="assigned_user")

  comments: List["Comments"] = Relationship(back_populates="author")

  institutions: List["InstitutionWithUser"] = Relationship(
    back_populates="user",
    sa_relationship_kwargs={"cascade": "all, delete-orphan"},
  )

  join_requests: List["ProjectJoinRequests"] = Relationship(
    back_populates="user",
    sa_relationship_kwargs={"cascade": "all, delete-orphan"}
  )
