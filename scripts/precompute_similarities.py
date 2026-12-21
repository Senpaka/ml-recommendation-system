import argparse
from itertools import batched

import joblib
from sqlalchemy import delete, insert, select

from core.database.models.movie_similarities import MovieSimilarity
from core.database.models.movies import Movie
from core.database.repositories.movie import MovieRepository
from core.database.session import LocalSession
from core.paths import ARTIFACTS_DIR
from src.retrieval import RetrievalPipeline

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Precompute movie similarities")
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--movie-id", type=int)
    scope.add_argument("--all", action="store_true")

    parser.add_argument("--k", type=int, default=20)
    parser.add_argument("--model-version", type=str, required=True)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    if args.batch_size <= 0 or args.k <= 0:
        parser.error("Batch size and k must be more than 0")

    if args.movie_id is not None and args.movie_id <= 0:
        parser.error("Movie id must be positive")

    artifacts_path = ARTIFACTS_DIR / args.model_version

    retrieval: RetrievalPipeline = joblib.load(artifacts_path / "retrieval.joblib")
    similarity_model = retrieval.similarity_model

    if args.k > similarity_model.k_neighbors:
        parser.error(
            f"K must be less than or equal to k_neighbors={similarity_model.k_neighbors}"
        )

    with LocalSession.begin() as session:
        repository = MovieRepository(session=session)
        if args.all:
            movie_ids = repository.get_movie_ids()
        else:
            existing_id = session.scalar(
                select(Movie.id).where(Movie.id == args.movie_id)
            )

            if existing_id is None:
                parser.error(f"Movie ID {args.movie_id} does not exist")

            movie_ids = [existing_id]

    for i, batch in enumerate(
        batched(movie_ids, args.batch_size, strict=False), start=1
    ):
        similarities: list[dict[str, int | float | str]] = []

        for movie_id in batch:
            similarity = similarity_model.similar_movies(movie_id=movie_id, k=args.k)

            similarities.extend(
                {
                    "movie_id": movie_id,
                    "similar_movie_id": similar_movie_id,
                    "similarity": score,
                    "position": position,
                    "model_version": args.model_version,
                }
                for position, (similar_movie_id, score) in enumerate(
                    similarity, start=1
                )
            )

        with LocalSession.begin() as session:
            session.execute(
                delete(MovieSimilarity).where(MovieSimilarity.movie_id.in_(batch))
            )

            if similarities:
                session.execute(insert(MovieSimilarity), similarities)

        print(
            f"[batch #{i}] готов: movies={len(batch)} similarities={len(similarities)}"
        )
