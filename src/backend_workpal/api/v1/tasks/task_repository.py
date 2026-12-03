from sqlalchemy import exists, or_
from sqlmodel import Session, col, delete, select
from backend_workpal.database.database import save
from ..tasks.models import Tasks
from ..projects.models import Projects
from ..project_members.models import ProjectMembers
from ..skills.models import Skills
from ..task_with_skill.models import TaskWithSkill
from ..comments.comments_models import Comments


class TaskRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self, statement=None) -> list[Tasks]:
        query = statement if statement is not None else select(Tasks)
        return list(self.db.exec(query).all())

    def get_by_id(self, task_id: int) -> Tasks | None:
        return self.db.get(Tasks, task_id)

    def get_by_ids(self, task_id: list[int], statement=None) -> list[Tasks]:
        if not task_id:
            return []
        query = statement if statement is not None else select(Tasks)
        return list(self.db.exec(query.where(col(Tasks.id).in_(set(task_id)))).all())

    def list_by_project(self, project_id: int, statement=None) -> list[Tasks]:
        query = statement if statement is not None else select(Tasks)
        return list(self.db.exec(query.where(Tasks.project_id == project_id)).all())

    def build_statement(
        self,
        actor_id,
        privileged,
        *,
        project_id=None,
        user_id=None,
        skill_ids=(),
        status=None,
        offset=0,
        limit=20,
    ):
        query = select(Tasks).join(Projects, Projects.id == Tasks.project_id)
        if not privileged:
            member = exists().where(
                ProjectMembers.project_id == Projects.id,
                ProjectMembers.user_id == actor_id,
            )
            query = query.where(
                or_(
                    Projects.created_by_id == actor_id,
                    Projects.supervisor_user_id == actor_id,
                    member,
                )
            )
        if project_id is not None:
            query = query.where(Tasks.project_id == project_id)
        if user_id is not None:
            query = query.where(Tasks.user_id == user_id)
        if status is not None:
            query = query.where(Tasks.status == status)
        for skill_id in set(skill_ids):
            query = query.where(
                exists().where(
                    TaskWithSkill.task_id == Tasks.id,
                    TaskWithSkill.skill_id == skill_id,
                )
            )
        return query.order_by(Tasks.id).offset(offset).limit(limit)

    def existing_skill_ids(self, ids):
        return (
            set(self.db.exec(select(Skills.id).where(Skills.id.in_(ids))).all())
            if ids
            else set()
        )

    def replace_skills(self, task_id, ids):
        self.db.exec(delete(TaskWithSkill).where(TaskWithSkill.task_id == task_id))
        for skill_id in set(ids):
            self.db.add(TaskWithSkill(task_id=task_id, skill_id=skill_id))

    def save(self, task: Tasks, *, commit=True) -> Tasks:
        if commit:
            return save(self.db, task)
        self.db.add(task)
        self.db.flush()
        return task

    def delete(self, task: Tasks, *, commit=True) -> None:
        self.db.exec(delete(TaskWithSkill).where(TaskWithSkill.task_id == task.id))
        self.db.exec(delete(Comments).where(Comments.task_id == task.id))
        self.db.delete(task)
        if commit:
            self.db.commit()