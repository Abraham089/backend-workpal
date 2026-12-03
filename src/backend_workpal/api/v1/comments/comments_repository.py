from sqlmodel import Session, select
from .comments_models import Comments


class CommentRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, comment_id):
        return self.db.get(Comments, comment_id)

    def list_by_target(self, *, task_id=None, project_id=None, offset=0, limit=20):
        query = select(Comments)
        query = (
            query.where(Comments.task_id == task_id)
            if task_id is not None
            else query.where(Comments.project_id == project_id)
        )
        return list(
            self.db.exec(query.order_by(Comments.id).offset(offset).limit(limit)).all()
        )

    def save(self, comment, *, commit=True):
        self.db.add(comment)
        if commit:
            self.db.commit()
            self.db.refresh(comment)
        else:
            self.db.flush()
        return comment

    def delete(self, comment, *, commit=True):
        self.db.delete(comment)
        if commit:
            self.db.commit()
