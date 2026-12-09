from pathlib import Path
from typing import Any, Self

from src.artifacts import load_artifacts
from src.inference import RecommendationPipeline


class RecommendationService(RecommendationPipeline):
    def __init__(self, artifacts: dict[str, Any]) -> None:
        self.artifacts = artifacts
        super().__init__(
            ranker=artifacts["ranker"],
            retrieval=artifacts["retrieval"],
            history=artifacts["history"],
            users=artifacts["users"],
            movies=artifacts["movies"],
            feature_columns=artifacts["metadata"]["feature_columns"],
            cat_features=artifacts["metadata"]["cat_features"],
        )

    @classmethod
    def from_artifacts(cls, path: str | Path) -> Self:

        path = Path(path)

        if not path.is_dir():
            raise FileNotFoundError(f"Artifacts directory not found {path}")

        return cls(artifacts=load_artifacts(str(path)))
