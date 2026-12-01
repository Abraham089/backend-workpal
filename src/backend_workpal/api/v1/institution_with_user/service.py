from sqlmodel import Session, select, col
from sqlalchemy.orm import joinedload
from .models import InstitutionWithUser, InstitutionWithUserCreate
from backend_workpal.database.database import save

class InstitutionWithUserService:
  def read_institutional_user_by_institution_and_user_id(
      self,
      user_id: int,
      institution_id: int,
      session: Session
      ):
    
    statement = select(InstitutionWithUser).options(
      joinedload(InstitutionWithUser.user),
      joinedload(InstitutionWithUser.institution)
      ).where(
        InstitutionWithUser.institution_id == institution_id,
        InstitutionWithUser.user_id == user_id
      )

    institutional_user = session.exec(statement).unique().first()
    
    return institutional_user
  
  def create_new_institutional_user(
      self,
      institution_id: int,
      new_institutional_user_data: InstitutionWithUserCreate,
      session: Session
      ):

    existing_institutional_user = self.read_institutional_user_by_institution_and_user_id(new_institutional_user_data.user_id, institution_id, session)

    if existing_institutional_user:
      return None
    
    new_institutional_user = InstitutionWithUser(
      institution_id=institution_id,
      user_id=new_institutional_user_data.user_id,
      institutional_role=new_institutional_user_data.institutional_role
    )

    saved_institutional_user = save(session, new_institutional_user)
    session.refresh(new_institutional_user, ["institution", "user"])

    return saved_institutional_user
  