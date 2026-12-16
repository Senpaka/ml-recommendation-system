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

export const scoreFormat = new Intl.NumberFormat('ru-RU', {
  minimumFractionDigits: 1, maximumFractionDigits: 1,
})

export function genreNames(movie: Movie) {
  return movie.genres.map(genre => genresRu[genre] ?? genre)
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
  const { release_year: year, average_rating: average, ratings_count: count } = movie
  const name = movie.title || 'Фильм №' + movie.movie_id
  const genres = genreNames(movie)

  return <>
    <div className="poster">
      <Cover variant={(movie.movie_id - 1) % 5}/>
      {showRating && <span className="badge">Моя оценка: {movie.rating ?? '—'}</span>}
      {rank && <span className="badge">#{rank}</span>}
    </div>
    <div className="mt-3 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-zinc-400">
      {year && <span>{year}</span>}
      {average != null && count > 0
        ? <span className="inline-flex items-center gap-1" title="Средняя оценка из 5 и число голосов">
            <Star size={14} color="#ffcf73" fill="#ffcf73" aria-hidden="true"/>
            <span className="sr-only">Средняя оценка из 5</span>
            <strong className="text-amber-200">{scoreFormat.format(average)}</strong>
            <span className="sr-only">Число голосов</span>
            ({count.toLocaleString('ru-RU')})
          </span>
        : count === 0 && <span>Нет оценок</span>}
    </div>
    <h3 className="mt-1 font-semibold leading-snug wrap-anywhere">{name}</h3>
    {genres.length > 0 && <p className="mt-1 text-sm text-zinc-400">{genres.join(' · ')}</p>}
  </>
}
