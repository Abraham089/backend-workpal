from sqlmodel import create_engine, SQLModel, Session
from backend_workpal.api.v1.task_with_skill.models import TaskWithSkill
from backend_workpal.api.v1.tasks.models import Tasks
from backend_workpal.api.v1.skills.models import Skills
from backend_workpal.api.v1.roles.models import Roles
from backend_workpal.api.v1.comments.models import Comments
from backend_workpal.api.v1.institutions.models import Institutions
from backend_workpal.api.v1.institution_with_user.models import InstitutionWithUser
from backend_workpal.api.v1.users.models import Users, UserResponse, UserSummary
from backend_workpal.api.v1.projects.models import Projects, ProjectResponse, ProjectSummary
from backend_workpal.api.v1.project_members.models import ProjectMembers, ProjectMemberResponse
from backend_workpal.api.v1.project_join_requests.models import ProjectJoinRequests
from sqlalchemy import event
from backend_workpal.core.config import settings
from sqlalchemy import event
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.pool import ConnectionPoolEntry

ProjectMemberResponse.model_rebuild()
UserResponse.model_rebuild()
ProjectResponse.model_rebuild()

es_sqlite = settings.DATABASE_URL.startswith("sqlite")
engine = create_engine(
    settings.DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    hide_parameters= {"CHECK_SAME_THREAD": False} if  es_sqlite else {},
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

def save(session: Session, model_instance):
    session.add(model_instance)
    session.commit()
    session.refresh(model_instance)
    return model_instance


# if __name__ == "__main__":
#     create_db_and_tables()