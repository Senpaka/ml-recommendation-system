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


class Recommendation(Base):
    __tablename__ = "recommendations"

    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_recommendations_user_movie"),
        UniqueConstraint(
            "user_id", "position", name="uq_recommendations_user_position"
        ),
        CheckConstraint("position >= 1", name="ck_recommendations_positive_position"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    movie_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("movies.id", ondelete="CASCADE"),
        nullable=False,
    )

    position: Mapped[int] = mapped_column(BigInteger, nullable=False)

    score: Mapped[float] = mapped_column(Float, nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
