import pandas as pd
from sqlalchemy import Connection


def load_training_data_from_db(
    connection: Connection,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load training data from the database."""
    users = pd.read_sql_query(
        """
        SELECT id AS user_id, gender, age_group, occupation, zip_code
        FROM users
        ORDER BY id
        """,
        connection,
    )
    movies = pd.read_sql_query(
        """
        SELECT id AS movie_id, title, release_year
        FROM movies
        ORDER BY id
        """,
        connection,
    )
    movie_genres = pd.read_sql_query(
        """
        SELECT mg.movie_id, g.name AS genre
        FROM movie_genres AS mg
        JOIN genres AS g ON g.id = mg.genre_id
        """,
        connection,
    )
    
    genre_flags = pd.crosstab(movie_genres["movie_id"], movie_genres["genre"])
    genre_flags = genre_flags.reindex(movies["movie_id"], fill_value=0).astype("int8")
    movies = movies.join(genre_flags, on="movie_id")

    ratings = pd.read_sql_query(
        """
        SELECT user_id, movie_id, rating,
               floor(EXTRACT(EPOCH FROM rated_at))::bigint AS timestamp
        FROM ratings
        ORDER BY user_id, rated_at, movie_id
        """,
        connection,
    )
    return users, movies, ratings
