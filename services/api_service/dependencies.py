

from alembic.migration import Iterator
from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker


def get_db(request: Request) -> Iterator[Session]:
    """
    Get a datatbase session
    """

    session_factory: sessionmaker[Session] = request.app.state.session_factory

    with session_factory() as session:
        yield session