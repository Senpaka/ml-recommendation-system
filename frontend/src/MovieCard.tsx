import { useState, type ReactNode } from 'react'
import { useViewer } from './locale'
import { Star } from 'lucide-react'
import { Link } from 'react-router'
import type { Movie, Section } from './api'
import { Cover } from './Artwork'

const genresRu: Record<string, string> = {
  Action: 'Боевик', Adventure: 'Приключения', Animation: 'Мультфильм',
  "Children's": 'Детский', Comedy: 'Комедия', Crime: 'Криминал',
  Documentary: 'Документальный', Drama: 'Драма', Fantasy: 'Фэнтези',
  'Film-Noir': 'Нуар', Horror: 'Ужасы', Musical: 'Мюзикл', Mystery: 'Детектив',
  Romance: 'Мелодрама', 'Sci-Fi': 'Фантастика', Thriller: 'Триллер',
  War: 'Военный', Western: 'Вестерн',
}

export function genreNames(movie: Movie, ru: boolean) {
  return ru ? movie.genres.map(genre => genresRu[genre] ?? genre) : movie.genres
}

type ImageProps = {
  path: string
  backdrop?: boolean
  lazy?: boolean
  fallback?: ReactNode
}

export function TmdbImage({ path, backdrop, lazy, fallback = null }: ImageProps) {
  const [failed, setFailed] = useState(false)
  if (failed) return fallback
  const size = backdrop ? 'w1280' : 'w500'
  return <img alt="" className={backdrop ? 'backdrop' : 'cover'}
    src={`https://image.tmdb.org/t/p/${size}${path}`}
    loading={lazy ? 'lazy' : 'eager'} onError={() => setFailed(true)} />
}

export function Poster({ movie, lazy }: { movie: Movie; lazy?: boolean }) {
  const fallback = <Cover variant={(movie.movie_id - 1) % 5}/>
  return movie.poster_path
    ? <TmdbImage key={movie.poster_path} path={movie.poster_path} lazy={lazy} fallback={fallback} />
    : fallback
}

type GridProps = { movies: Movie[]; demo: boolean; section: Section | 'similar' }

export function MovieGrid({ movies, demo, section }: GridProps) {
  return <ol className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-x-5 gap-y-8">
    {movies.map((movie, index) =>
      <li key={movie.movie_id} className="min-w-0">
        <Link className="movie-link" state={{ fromCard: true }}
          to={(demo ? '/demo/movies/' : '/movies/') + movie.movie_id}>
          <MovieCard movie={movie} rank={section === 'recommendations' ? index + 1 : null}
            showRating={section === 'history'} />
        </Link>
      </li>)}
  </ol>
}

function MovieCard({ movie, rank, showRating }: { movie: Movie; rank: number | null; showRating: boolean }) {
  const { t, ru, score, number } = useViewer()
  const { release_year: year, average_rating: average, ratings_count: count } = movie
  const name = movie.title || t('Фильм №', 'Movie #') + movie.movie_id
  const genres = genreNames(movie, ru)

  return <>
    <div className="poster">
      <Poster movie={movie} lazy />
      {showRating && <span className="badge">{t('Моя оценка', 'My rating')} {movie.rating ?? '—'}</span>}
      {rank && <span className="badge">#{rank}</span>}
    </div>
    <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-zinc-400">
      {year && <span>{year}</span>}
      {average != null && count > 0
        ? <span className="inline-flex items-center gap-1" title={t('Средняя оценка из 5 и число голосов', 'Average out of 5 and vote count')}>
            <Star size={14} color="#ffcf73" fill="#ffcf73" aria-hidden="true"/>
            <span className="sr-only">{t('Средняя оценка из 5', 'Average out of 5')}</span>
            <strong className="text-amber-200">{score.format(average)}</strong>
            <span className="sr-only">{t('Число голосов', 'Vote count')}</span>
            ({number.format(count)})
          </span>
        : count === 0 && <span>{t('Нет оценок', 'No ratings')}</span>}
    </div>
    <h3 className="mt-1 font-semibold leading-snug wrap-anywhere">{name}</h3>
    {genres.length > 0 && <p className="mt-1 text-sm text-zinc-400">{genres.join(' · ')}</p>}
  </>
}
