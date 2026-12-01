from sqlmodel import SQLModel, Field, Relationship, String, UniqueConstraint
from typing import TYPE_CHECKING, List
from enum import Enum

if TYPE_CHECKING:
  from ..institutions.models import Institutions, InstitutionSummary
  from ..users.models import Users, UserSummary

class InstitutionalRole(str, Enum):
  ADMIN = "Admin"
  MAJOR = "Major"
  COORDINATOR = "Coordinator"
  TEACHER = "Teacher"
  STUDENT = "Student"

class InstitutionWithUserCreate(SQLModel):
  user_id: int
  institutional_role: InstitutionalRole
  active: bool = Field(default=True)

class UserInstitutionMembershipResponse(SQLModel):
  institution: "InstitutionSummary"
  institutional_role: InstitutionalRole
  active: bool

class InstitutionMemberResponse(SQLModel):
  user: "UserSummary"
  institutional_role: InstitutionalRole
  active: bool

class InstitutionWithUser(SQLModel, table=True):
  __table_args__ = (UniqueConstraint("user_id", "institution_id"),)
  institution_id: int = Field(
    foreign_key="institutions.id", primary_key=True, ondelete="CASCADE"
    )
  user_id: int = Field(
    foreign_key="users.id", primary_key=True, ondelete="CASCADE"
    )
  institutional_role: InstitutionalRole = Field(
    default=InstitutionalRole.STUDENT, sa_type=String(15)
    )
  active: bool = Field(default=True)

  institution: "Institutions" = Relationship(back_populates="users")
  user: "Users" = Relationship(back_populates="institutions")
