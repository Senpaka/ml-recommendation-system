import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, ExternalLink, Play, Star } from 'lucide-react'
import { Link, useLocation, useNavigate, useParams } from 'react-router'
import { getMovie, getSimilar, type MovieDetails } from './api'
import { useViewer } from './locale'
import { genreNames, MovieGrid, Poster, TmdbImage } from './MovieCard'

function Ratings({ movie }: { movie: MovieDetails }) {
  const { t, number, score } = useViewer()
  const total = movie.ratings_count
  return <section className="distribution">
    <h2>{t('Распределение оценок', 'Rating distribution')}</h2>
    {total === 0 ? <p className="text-zinc-400">{t('Пока никто не оценил этот фильм.', 'No ratings yet.')}</p>
      : <ol className="grid gap-2.5">
        {[5, 4, 3, 2, 1].map(stars => {
          const count = movie.rating_dist[stars - 1]
          const percent = 100 * count / total
          return <li key={stars} className="rating-row" title={score.format(percent) + '%'}>
            <span>{stars} <Star size={13} fill="currentColor" aria-hidden="true"/></span>
            <div className="track"><div style={{ width: percent + '%' }} /></div>
            <span className="text-right">{number.format(count)}</span>
          </li>
        })}
      </ol>}
  </section>
}

function SimilarMovies({ movie, demo }: { movie: MovieDetails; demo: boolean }) {
  const { t, language } = useViewer()
  const query = useQuery({
    queryKey: ['similar', demo, movie.movie_id, language],
    queryFn: ({ signal }) => getSimilar(movie, demo, language, signal),
  })
  return <section className="mt-10">
    <h2 className="mb-2">{t('Похожие фильмы', 'Similar movies')}</h2>
    {query.isPending ? <p role="status">{t('Ищем похожие фильмы…', 'Finding similar movies…')}</p>
      : query.isError ? <Failure error={query.error} retry={query.refetch} />
      : query.data.length === 0 ? <p role="status">{t('Для этого фильма пока нет похожих.', 'No similar movies yet.')}</p>
      : <>
        <p className="mb-5 text-zinc-400 text-sm">
          {demo ? t('Демоподборка по общим жанрам', 'Demo picks based on shared genres')
            : t('Эти фильмы понравились тем же зрителям', 'Viewers also liked these movies')}
        </p>
        <MovieGrid movies={query.data} section="similar" demo={demo} />
      </>}
  </section>
}

function Failure({ error, retry }: { error: Error; retry: () => void }) {
  const { t } = useViewer()
  return <div role="alert" className="grid justify-items-start gap-4">
    {error.message}
    <button className="primary" onClick={() => retry()}>{t('Повторить', 'Retry')}</button>
  </div>
}

function Summary({ movie, demo }: { movie: MovieDetails; demo: boolean }) {
  const { t, ru, number, score, votes } = useViewer()
  const count = movie.ratings_count
  const form = votes.select(count)
  const unit = form === 'one' ? t('оценка', 'rating') : t(form === 'few' ? 'оценки' : 'оценок', 'ratings')
  const original = movie.original_title?.trim()
  const genres = genreNames(movie, ru)
  return <div className="movie-summary">
    <p className="eyebrow">
      {demo ? t('Деморежим', 'Demo mode') : 'MovieLens'}
      {movie.release_year && ' · ' + movie.release_year}
      {movie.runtime != null && movie.runtime > 0 && <> · <span className="whitespace-nowrap">{movie.runtime}{t(' мин', ' min')}</span></>}
    </p>
    <h1>{movie.title || t('Фильм №', 'Movie #') + movie.movie_id}</h1>
    {original && original !== movie.title && <p className="mb-3 text-zinc-300">{original}</p>}
    {genres.length > 0 && <p>{genres.join(' · ')}</p>}
    {movie.average_rating != null && count > 0 &&
      <div className="score">
        <Star size={24} fill="currentColor" aria-hidden="true"/>
        <strong>{score.format(movie.average_rating)}</strong>
        <span>{t('из 5', 'out of 5')}</span>
        <span>{number.format(count)} {unit}</span>
      </div>}
    {movie.tmdb_vote_average != null && movie.tmdb_vote_count !== 0 &&
      <p className="mt-1 text-sm text-zinc-300">TMDB <strong>{score.format(movie.tmdb_vote_average)} / 10</strong>
        {movie.tmdb_vote_count != null && ' (' + number.format(movie.tmdb_vote_count) + ')'}
      </p>}
  </div>
}

function MovieLinks({ movie }: { movie: MovieDetails }) {
  const { t } = useViewer()
  const trailer = movie.trailer_key?.trim()
  const imdb = movie.imdb_id?.trim()
  if (!trailer && !movie.tmdb_id && !imdb) return null
  return <div className="movie-links">
    {trailer && <a className="primary" target="_blank" rel="noopener noreferrer"
      href={'https://www.youtube.com/watch?v=' + encodeURIComponent(trailer)}>
      <Play size={16} fill="currentColor"/>{t('Трейлер', 'Trailer')} · YouTube
    </a>}
    {movie.tmdb_id != null && <a target="_blank" rel="noopener noreferrer"
      href={'https://www.themoviedb.org/movie/' + movie.tmdb_id}>TMDB <ExternalLink size={14}/></a>}
    {imdb && <a target="_blank" rel="noopener noreferrer"
      href={'https://www.imdb.com/title/' + encodeURIComponent(imdb) + '/'}>IMDb <ExternalLink size={14}/></a>}
  </div>
}

export default function MoviePage({ demo }: { demo: boolean }) {
  const { language, t } = useViewer()
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { state } = useLocation()
  const valid = /^[1-9]\d{0,18}$/.test(id) && BigInt(id) <= 9223372036854775807n
  const query = useQuery({
    queryKey: ['movie', demo, id, language],
    queryFn: ({ signal }) => getMovie(id, demo, language, signal),
    enabled: valid,
  })
  const movie = query.data
  const name = movie?.title || t('Фильм №', 'Movie #') + id
  return <>
    <title>{movie ? name + ' — Кадр' : t('Фильм — Кадр', 'Movie — Кадр')}</title>
    {state?.fromCard
      ? <button className="back" onClick={() => navigate(-1)}><ArrowLeft size={18}/>{t('Назад', 'Back')}</button>
      : <Link className="back" to="/"><ArrowLeft size={18}/>{t('К подборке', 'For you')}</Link>}
    {!valid ? <p role="alert">{t('Некорректный ID фильма.', 'Invalid movie ID.')}</p>
      : query.isError ? <Failure error={query.error} retry={query.refetch} />
      : !movie ? <p role="status">{t('Загружаем фильм…', 'Loading movie…')}</p>
      : <>
        <article>
          <div className="movie-detail">
            {movie.backdrop_path && <TmdbImage key={movie.backdrop_path} path={movie.backdrop_path} backdrop />}
            <div className="poster"><Poster movie={movie}/></div>
            <Summary movie={movie} demo={demo}/>
            <Ratings movie={movie} />
            <MovieLinks movie={movie}/>
          </div>
          {movie.tagline && <p className="mt-7 text-lg text-violet-200 italic wrap-anywhere">{movie.tagline}</p>}
          {movie.overview && <p className="mt-4 max-w-4xl leading-relaxed text-zinc-200 wrap-anywhere">{movie.overview}</p>}
        </article>
        <SimilarMovies movie={movie} demo={demo}/>
      </>}
  </>
}
