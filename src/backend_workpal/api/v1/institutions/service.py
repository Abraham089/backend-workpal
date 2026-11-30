from sqlmodel import Session, select
from sqlalchemy.orm import joinedload

from .models import Institutions, InstitutionCreate, InstitutionUpdate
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

  def create_institution(self, institution_data: InstitutionCreate, session: Session):
    new_institution = Institutions.model_validate(institution_data)

    save(session, new_institution)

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
