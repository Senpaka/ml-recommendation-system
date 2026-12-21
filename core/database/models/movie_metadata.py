from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.database.base import Base


class MovieMetadata(Base):
    __tablename__ = "movie_metadata"

    __table_args__ = (
        CheckConstraint(
            "popularity >= 0",
            name="ck_movie_metadata_popularity",
        ),
        CheckConstraint(
            "vote_average BETWEEN 0 AND 10",
            name="ck_movie_metadata_vote_average",
        ),
        CheckConstraint(
            "vote_count >= 0",
            name="ck_movie_metadata_vote_count",
        ),
        CheckConstraint(
            "runtime >= 0",
            name="ck_movie_metadata_runtime",
        ),
    )

    tmdb_id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=False,
    )

    backdrop_path: Mapped[str | None] = mapped_column(
        String,
        nullable=True,
    )

    original_title: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )

    popularity: Mapped[float] = mapped_column(Float)

    release_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    runtime: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String,
    )

    vote_average: Mapped[float] = mapped_column(
        Float,
    )

    vote_count: Mapped[int] = mapped_column(
        BigInteger,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )


class TrailerLinks(Base):
    __tablename__ = "trailer_links"

    __table_args__ = (
        UniqueConstraint(
            "tmdb_id",
            "site",
            "key",
            name="uq_movie_trailer",
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)

    tmdb_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("movie_metadata.tmdb_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String,
    )

    key: Mapped[str] = mapped_column(
        String,
    )

    site: Mapped[str] = mapped_column(
        String,
    )

    size: Mapped[int] = mapped_column(
        Integer,
    )

    type: Mapped[str] = mapped_column(
        String(64),
    )

    official: Mapped[bool] = mapped_column(Boolean)

    published_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    iso_639_1: Mapped[str] = mapped_column(
        String,
    )
