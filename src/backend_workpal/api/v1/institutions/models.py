from sqlmodel import SQLModel, Field, Relationship
from typing import TYPE_CHECKING, List
from ..institution_with_user.models import InstitutionWithUser, InstitutionMemberResponse

if TYPE_CHECKING:
  from ..users.models import Users

class InstitutionBase(SQLModel):
  name: str = Field(unique=True)
  description: str = Field(max_length=500)
  color: str = Field(max_length=6)
  logo: str = Field(unique=True)

class InstitutionCreate(InstitutionBase):
  admin_user_id: int

class InstitutionUpdate(SQLModel):
  name: str
  description: str
  color: str
  logo: str

class InstitutionSummary(InstitutionBase):
  id: int

class InstitutionResponse(InstitutionBase):
  id: int
  users: List[InstitutionMemberResponse]

class Institutions(InstitutionBase, table=True):
  id: int = Field(default=None, primary_key=True)

  users: List["InstitutionWithUser"] = Relationship(
    back_populates="institution",
    sa_relationship_kwargs={"cascade": "all, delete-orphan"},
  )
