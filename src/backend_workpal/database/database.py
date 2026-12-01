from sqlalchemy import event
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.pool import ConnectionPoolEntry
from sqlmodel import SQLModel, Session, create_engine

import backend_workpal.database.models_registry
from backend_workpal.api.v1.institution_with_user.models import (
    InstitutionMemberResponse,
    UserInstitutionMembershipResponse,
)
from backend_workpal.api.v1.institutions.models import InstitutionSummary
from backend_workpal.api.v1.project_members.models import ProjectMemberResponse
from backend_workpal.api.v1.projects.models import ProjectResponse, ProjectSummary
from backend_workpal.api.v1.users.models import UserResponse, UserSummary
from backend_workpal.core.db_config import db_settings



ProjectMemberResponse.model_rebuild()
UserResponse.model_rebuild()
ProjectResponse.model_rebuild()


ESQUEMAS_A_RECONSTRUIR = (ProjectMemberResponse, UserResponse, ProjectResponse)
NOMBRES_DE_ESQUEMAS = {
    clase.__name__: clase
    for clase in (UserSummary, ProjectSummary, *ESQUEMAS_A_RECONSTRUIR)
}
for esquema in ESQUEMAS_A_RECONSTRUIR:
    esquema.model_rebuild(_types_namespace=NOMBRES_DE_ESQUEMAS)
    
    
es_sqlite = db_settings.DATABASE_URL.startswith("sqlite")
engine = create_engine(
    db_settings.DATABASE_URL,
    echo=db_settings.DATABASE_ECHO,
    hide_parameters= not db_settings.DATABASE_ECHO  , 
    connect_args= {"CHECK_SAME_THREAD": False} if  es_sqlite else {},
    pool_pre_ping=not es_sqlite,
)

if es_sqlite:
    @event.listens_for(engine, "connect")
    def activar_llaves_foraneas(dbapi_connection: DBAPIConnection , connectiom_record : ConnectionPoolEntry) ->None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
        


# def create_db_and_tables():
#     SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session

# T generico es para que no pierda el tipo evita confusiones en las migracioens 
def save[T: SQLModel] (session: Session, model_instance : T)-> T:
    session.add(model_instance)
    session.commit()
    session.refresh(model_instance)
    return model_instance


# if __name__ == "__main__":
#     create_db_and_tables()