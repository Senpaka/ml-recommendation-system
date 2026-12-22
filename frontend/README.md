# Кадр

## Run the React app

Use Node.js 24 and pnpm 11. From the repository root, run

```powershell
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open the Local URL printed by Vite, usually http://localhost:5173.
Keep the terminal open while using the app. Press Ctrl+C to stop it.
Use `pnpm build` to check TypeScript and create a production build in `dist/`.

## Try the demo

The default demo profile works without the API. It uses local illustrations,
sample ratings and genre overlap for similar movies. Open a movie from the
collection or rating history, or go directly to `/demo/movies/1`.

Choose RU or EN in the header to change the interface, movie titles and
number formatting. The language defaults to Russian and persists in
`localStorage`. The selected profile stays in `sessionStorage` for the tab.

## Populate a fresh demo database

Use a separate empty PostgreSQL database for this example. With the
Compose environment configured for that database, run these commands
from the repository root. Wait for the first command to complete.

```powershell
docker compose up -d --build --wait api
docker compose run --rm --no-deps api python -m scripts.seed_demo
```

Alternatively, with Poetry and `DATABASE_URL` pointing to an empty demo
database, run `poetry run alembic upgrade head` followed by
`poetry run python -m scripts.seed_demo`. Start the API against that same
database. The [seed script](../scripts/seed_demo.py) skips nonempty
application tables and never clears existing data.

Start Vite as above and enter one of the printed numeric IDs in the profile
menu. On a fresh database try 1, 11, 21, 31 and 41 for different themes.
The browser's default demo profile still uses its own offline sample.

The [catalog](../scripts/demo_movies.json) contains 50 real films with
English and Russian summaries. Titles, external IDs, artwork paths,
trailer references and TMDB statistics come from a local catalog snapshot.
The script requires no TMDB token or model artifacts. Images and videos
require network access when viewed.

All 50 disabled profiles, their ratings, recommendations and similar movie
lists are synthetic fixtures (`demo-fixture-v1`). Use them to exercise the
API and UI only. The UI retains the MovieLens labels for these sample
ratings. Keep this database separate from training and evaluation data.

## Connect to MovieLens

With Docker Desktop running and the project environment configured,
open a second terminal at the repository root and run

```powershell
docker compose up -d --build api
```

Compose starts PostgreSQL and applies migrations. The database needs users,
ratings and precomputed recommendations and similarities. Check
[API readiness](http://127.0.0.1:8000/health/ready), open the profile menu
and enter an existing MovieLens user ID. History shows up to 20 recent ratings.
An empty list can mean that no results have been computed for this ID.

Vite forwards `/api/recommendations/1?k=10&language=ru-RU` to
`http://127.0.0.1:8000/recommendations/1?k=10&language=ru-RU`.
Compare the browser's Network response with the same request in
[Swagger UI](http://127.0.0.1:8000/docs). The FastAPI route `/frontend`
still serves the legacy page. For production, proxy `/api` to FastAPI
with the prefix stripped and serve `index.html` for client-side routes.

## Check the integration

- [App.tsx](src/App.tsx) manages profile and language selection.
  [main.tsx](src/main.tsx) configures routes and a one-minute freshness
  interval. Every movie query includes the language in its cache key.
- [api.ts](src/api.ts) requests `ru-RU` or `en-US`. The API reads stored
  metadata and falls back to English for each missing translation.
  MovieLens titles remain available without TMDB enrichment.
- [MovieCard.tsx](src/MovieCard.tsx) loads posters from the TMDB image CDN.
  Missing or failed images use local [illustrations](src/Artwork.tsx).
  The star shows the MovieLens average out of five. History badges show
  the selected user's rating.
- [MoviePage.tsx](src/MoviePage.tsx) loads `/movies/{id}` and up to ten
  results from `/movies/{id}/similar`. For example, `/movies/538` always
  uses the API, even with a demo profile. Switch languages on the page
  and check both the movie and its similar titles. The TMDB score uses
  a ten-point scale. Missing details and links are omitted. Trailers
  open on YouTube in a new tab.

This product uses the TMDB API but is not endorsed or certified by TMDB.
