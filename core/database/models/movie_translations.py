from sqlalchemy import BigInteger, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from core.database.base import Base


class MovieTranslation(Base):
    __tablename__ = "movie_translations"

    tmdb_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("movie_metadata.tmdb_id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    )

    language: Mapped[str] = mapped_column(
        String,
        primary_key=True,
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String,
    )

    overview: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    poster_path: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    tagline: Mapped[str | None] = mapped_column(
        Text,
    )
