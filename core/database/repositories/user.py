from sqlalchemy import select
from sqlalchemy.orm import Session

from core.database.models.users import User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_users_ids(self) -> list[int]:
        stmt = select(User.id).order_by(User.id)

        return list(self.session.scalars(stmt))
