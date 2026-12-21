from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator


class MovieSearchItem(BaseModel):
    id: int = Field(gt=0, description="Идентификатор фильма в TMDB")
    title: str = Field(description="Название фильма на языке выдачи")
    release_date: date | None = Field(description="Дата выхода фильма", default=None)
    popularity: float = Field(ge=0, description="Показатель популярности фильма в TMDB")

    @field_validator("release_date", mode="before")
    @classmethod
    def validate_date(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return value


class MovieSearchResult(BaseModel):
    results: list[MovieSearchItem] = Field(
        description="Фильмы на текущей странице поиска"
    )
    total_results: int = Field(
        ge=0, description="Число найденных фильмов на всех страницах"
    )


class MovieVideo(BaseModel):
    iso_639_1: str = Field(description="Код языка ролика по ISO 639-1")
    iso_3166_1: str = Field(description="Код страны ролика по ISO 3166-1")
    name: str = Field(description="Название ролика")
    key: str = Field(description="Идентификатор ролика на видеоплатформе")
    site: str = Field(description="Видеоплатформа, например YouTube")
    size: int = Field(gt=0, description="Разрешение видео, например 1080 для 1080p")
    type: str = Field(description="Тип ролика, например Trailer или Teaser")
    official: bool = Field(description="Отмечен ли ролик в TMDB как официальный")
    id: str = Field(description="Идентификатор записи о ролике в TMDB")
    published_at: datetime = Field(description="Дата и время публикации ролика")


class MovieVideosResponse(BaseModel):
    results: list[MovieVideo] = Field(description="Ролики, связанные с фильмом")


class MovieGenre(BaseModel):
    id: int = Field(gt=0, description="Идентификатор жанра в TMDB")
    name: str = Field(description="Название жанра")


class ProductionCompany(BaseModel):
    id: int = Field(gt=0, description="Идентификатор компании в TMDB")
    logo_path: str | None = Field(
        description="Путь к логотипу компании относительно базового URL изображений TMDB"
    )
    name: str = Field(description="Название компании")
    origin_country: str = Field(description="Код страны происхождения компании")


class ProductionCountry(BaseModel):
    iso_3166_1: str = Field(description="Код страны производства по ISO 3166-1")
    name: str = Field(description="Название страны производства")


class SpokenLanguage(BaseModel):
    english_name: str = Field(description="Название языка на английском")
    iso_639_1: str = Field(description="Код языка по ISO 639-1")
    name: str = Field(description="Название языка на самом языке")


class TranslationData(BaseModel):
    homepage: str | None = Field(description="")
    overview: str | None = Field(description="")
    tagline: str | None = Field(description="")
    title: str | None = Field(description="")

    @field_validator("homepage", "overview", "tagline", "title", mode="before")
    @classmethod
    def validate_date(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return value


class MovieTranslationItem(BaseModel):
    iso_639_1: str = Field(description="")
    iso_3166_1: str = Field(description="")
    name: str = Field(description="")
    english_name: str = Field(description="")
    data: TranslationData


class MovieTranslationsResponse(BaseModel):
    translations: list[MovieTranslationItem] = Field(alias="translations")


class MovieDetailsResult(BaseModel):
    adult: bool = Field(description="Отмечен ли фильм в TMDB как контент для взрослых")
    backdrop_path: str | None = Field(
        description="Путь к фоновому изображению фильма в TMDB"
    )
    budget: int | None = Field(ge=0, description="Бюджет фильма в долларах США")
    genres: list[MovieGenre] = Field(description="Жанры фильма")
    id: int = Field(gt=0, description="Идентификатор фильма в TMDB")
    imdb_id: str | None = Field(
        description="Идентификатор фильма в IMDb, например tt0076759"
    )
    origin_country: list[str] = Field(description="Коды стран происхождения фильма")
    original_language: str = Field(description="Код оригинального языка фильма")
    original_title: str = Field(description="Название фильма на языке оригинала")
    overview: str | None = Field(description="Краткое описание сюжета")
    popularity: float = Field(ge=0, description="Показатель популярности фильма в TMDB")
    poster_path: str | None = Field(description="Путь к постеру фильма в TMDB")
    production_companies: list[ProductionCompany] = Field(
        description="Компании, участвовавшие в производстве фильма"
    )
    production_countries: list[ProductionCountry] = Field(
        description="Страны производства фильма"
    )
    release_date: date | None = Field(description="Дата выхода фильма", default=None)
    revenue: int | None = Field(
        ge=0, description="Кассовые сборы фильма в долларах США"
    )
    runtime: int | None = Field(ge=0, description="Продолжительность фильма в минутах")
    spoken_languages: list[SpokenLanguage] = Field(
        description="Языки, на которых говорят в фильме"
    )
    status: str = Field(description="Статус производства или выпуска фильма")
    tagline: str = Field(description="Рекламный слоган фильма")
    title: str = Field(description="Название фильма на языке ответа")
    vote_average: float = Field(
        ge=0, le=10, description="Средняя оценка фильма в TMDB по десятибалльной шкале"
    )
    vote_count: int = Field(ge=0, description="Количество оценок фильма в TMDB")
    videos: MovieVideosResponse | None = Field(
        description="Подборка роликов из запроса с append_to_response=videos",
        default=None,
    )
    translations: MovieTranslationsResponse | None = None

    @field_validator("release_date", "overview", mode="before")
    @classmethod
    def validate_date(cls, value: object) -> object:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        return value
