import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Star } from 'lucide-react'
import { Link, useLocation, useNavigate, useParams } from 'react-router'
import { getMovie, getSimilar, type MovieDetails } from './api'
import { Cover } from './Artwork'
import { genreNames, MovieGrid, scoreFormat } from './MovieCard'

const number = new Intl.NumberFormat('ru-RU')
const votes = new Intl.PluralRules('ru-RU')

function voteLabel(count: number) {
  switch (votes.select(count)) {
    case 'one': return 'оценка'
    case 'few': return 'оценки'
    default: return 'оценок'
  }
}

function Ratings({ movie }: { movie: MovieDetails }) {
  const total = movie.ratings_count
  return <section className="distribution" aria-label="Распределение оценок">
    <h2>Распределение оценок</h2>
    {total === 0 ? <p className="text-zinc-400">Пока никто не оценил этот фильм.</p>
      : <ol className="grid gap-2.5">
        {[5, 4, 3, 2, 1].map(stars => {
          const count = movie.rating_dist[stars - 1]
          const percent = 100 * count / total
          return <li key={stars} className="rating-row" title={scoreFormat.format(percent) + '%'}>
            <span>{stars} <Star size={13} fill="currentColor" aria-hidden="true"/></span>
            <div className="track"><div style={{ width: percent + '%' }} /></div>
            <span className="text-right">{number.format(count)}</span>
          </li>
        })}
      </ol>}
  </section>
}

function SimilarMovies({ movie, demo }: { movie: MovieDetails; demo: boolean }) {
  const query = useQuery({
    queryKey: ['similar', demo, movie.movie_id],
    queryFn: ({ signal }) => getSimilar(movie, demo, signal),
  })
  return <section className="mt-10">
    <h2 className="mb-2">Похожие фильмы</h2>
    <p className="mb-5 text-zinc-400 text-sm">
      {demo ? 'Демоподборка по общим жанрам' : 'Эти фильмы понравились тем же зрителям'}
    </p>
    {query.isPending ? <p role="status">Ищем похожие фильмы…</p>
      : query.isError ? <Failure error={query.error} retry={query.refetch} />
      : query.data.length === 0 ? <p role="status">Для этого фильма пока нет похожих.</p>
      : <MovieGrid movies={query.data} section="similar" demo={demo} />}
  </section>
}

function Failure({ error, retry }: { error: Error; retry: () => void }) {
  return <div role="alert" className="grid justify-items-start gap-4">
    {error.message}
    <button className="primary" onClick={() => retry()}>Повторить</button>
  </div>
}

export default function MoviePage({ demo }: { demo: boolean }) {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { state } = useLocation()
  const valid = /^[1-9]\d{0,18}$/.test(id) && BigInt(id) <= 9223372036854775807n
  const query = useQuery({
    queryKey: ['movie', demo, id],
    queryFn: ({ signal }) => getMovie(id, demo, signal),
    enabled: valid,
  })
  const movie = query.data
  const name = movie?.title || 'Фильм №' + id
  return <>
    <title>{movie ? name + ' — Кадр' : 'Фильм — Кадр'}</title>
    {state?.fromCard
      ? <button className="back" onClick={() => navigate(-1)}><ArrowLeft size={18}/>Назад</button>
      : <Link className="back" to="/"><ArrowLeft size={18}/>К подборке</Link>}
    {!valid ? <p role="alert">Некорректный ID фильма.</p>
      : query.isError ? <Failure error={query.error} retry={query.refetch} />
      : !movie ? <p role="status">Загружаем фильм…</p>
      : <>
        <article className="movie-detail">
          <div className="poster"><Cover variant={(movie.movie_id - 1) % 5}/></div>
          <div className="movie-summary">
            <p className="eyebrow">{demo ? 'Деморежим' : 'MovieLens'}{movie.release_year && ' · ' + movie.release_year}</p>
            <h1>{name}</h1>
            <p className="text-zinc-300">{genreNames(movie).join(' · ')}</p>
            {movie.average_rating != null &&
              <div className="score">
                <Star size={24} fill="currentColor" aria-hidden="true"/>
                <strong>{scoreFormat.format(movie.average_rating)}</strong>
                <span>из 5</span>
                <span>{number.format(movie.ratings_count)} {voteLabel(movie.ratings_count)}</span>
              </div>}
          </div>
          <Ratings movie={movie} />
        </article>
        <SimilarMovies movie={movie} demo={demo}/>
      </>}
  </>
}
