from core.database.models.movies import Genre, Movie, movie_genres
from core.database.models.rating import Rating
from core.database.models.recommendation import Recommendation
from core.database.models.users import User

__all__ = [
    "Genre",
    "Movie",
    "Rating",
    "Recommendation",
    "User",
    "movie_genres",
]
