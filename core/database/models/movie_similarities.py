from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database.base import Base


class MovieSimilarity(Base):
    __tablename__ = "movie_similarities"

    __table_args__ = (
        UniqueConstraint("movie_id", "similar_movie_id", name="uq_similar_movie"),
        UniqueConstraint("movie_id", "position", name="uq_similar_movie_position"),
        CheckConstraint("position >= 1", name="ck_similar_positive_position"),
        CheckConstraint(
            "movie_id <> similar_movie_id", name="ck_similar_different_movies"
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)

    movie_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("movies.id", ondelete="CASCADE"),
        nullable=False,
    )

    similar_movie_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("movies.id", ondelete="CASCADE"),
        nullable=False,
    )

    similarity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    position: Mapped[int] = mapped_column(BigInteger, nullable=False)

    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
