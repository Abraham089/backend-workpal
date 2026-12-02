from fastapi import HTTPException, status
from sqlmodel import Session, select
from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError
from ..institution_with_user.models import InstitutionWithUser, InstitutionalRole
from .models import Institutions, InstitutionCreate, InstitutionUpdate
from ..users.models import Users
from backend_workpal.database.database import save

class InstitutionService:
  def get_all_institutions(self, session:Session):
    statement = select(Institutions).options(joinedload(Institutions.users))

    institutions = session.exec(statement).unique().all()

    return institutions
  def get_institution_by_id(self, institution_id: int, session: Session):
    statement = select(Institutions).options(
      joinedload(Institutions.users)
      ).where(Institutions.id == institution_id)

    institution = session.exec(statement).unique().first()

    return institution

  def get_certain_institutional_member(self, user_id: int, institution_id: int, session: Session):
    statement = select(
      Institutions,
      Users,
      InstitutionWithUser
      ).select_from(Institutions).outerjoin(
        Users, Users.id == user_id
      ).outerjoin(
        InstitutionWithUser,
        (InstitutionWithUser.institution_id == Institutions.id) &
        (InstitutionWithUser.user_id == user_id)
      ).where(Institutions.id == institution_id)

    row = session.exec(statement).first()

    if not row:
      return None, None, None
    
    return row

  def get_all_members_in_institution(self, institution_id: int, session: Session):
    statement = select(InstitutionWithUser).options(joinedload(InstitutionWithUser.user)).where(
      InstitutionWithUser.institution_id == institution_id
    )

    institutional_users = session.exec(statement).unique().all()
    
    return institutional_users

  def create_institution(self, institution_data: InstitutionCreate, session: Session):
    new_institution = Institutions.model_validate(institution_data.model_dump(exclude={"admin_user_id"}))

    session.add(new_institution)

    try:
      session.flush()
      session.add(InstitutionWithUser(
        institution_id=new_institution.id,
        user_id=institution_data.admin_user_id,
        institutional_role=InstitutionalRole.ADMIN
      ))
      session.commit()
    except IntegrityError:
      session.rollback()
      return None
    except Exception:
      session.rollback()
      raise

    session.refresh(new_institution, ["users"])

    return new_institution

  def update_institution(self, institution_id: int, update_institution_data: InstitutionUpdate, session: Session):
    updatable_institution = self.get_institution_by_id(institution_id, session)

    if not updatable_institution:
      return None

    institution_data = update_institution_data.model_dump(exclude_unset=True)

    updatable_institution.sqlmodel_update(institution_data)

    saved_institution = save(session, updatable_institution)

    session.refresh(saved_institution, ["users"])

    return saved_institution

  def delete_institution(self, institution_id: int, session: Session):
    institution = self.get_institution_by_id(institution_id, session)

    if not institution:
      return None

    session.delete(institution)
    session.commit()

    return institution_id
