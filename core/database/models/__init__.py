from core.database.models.movie_links import MovieLinks
from core.database.models.movie_metadata import MovieMetadata, TrailerLinks
from core.database.models.movie_similarities import MovieSimilarity
from core.database.models.movie_translations import MovieTranslation
from core.database.models.movies import Genre, Movie, movie_genres
from core.database.models.rating import Rating
from core.database.models.recommendation import Recommendation
from core.database.models.users import User

__all__ = [
    "Genre",
    "Movie",
    "MovieLinks",
    "MovieMetadata",
    "MovieSimilarity",
    "MovieTranslation",
    "Rating",
    "Recommendation",
    "TrailerLinks",
    "User",
    "movie_genres",
]
