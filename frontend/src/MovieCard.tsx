import { Star } from 'lucide-react'
import type { Movie } from './api'
import { Cover } from './Artwork'

const genresRu: Record<string, string> = {
  Action: 'Боевик', Adventure: 'Приключения', Animation: 'Мультфильм',
  "Children's": 'Детский', Comedy: 'Комедия', Crime: 'Криминал',
  Documentary: 'Документальный', Drama: 'Драма', Fantasy: 'Фэнтези',
  'Film-Noir': 'Нуар', Horror: 'Ужасы', Musical: 'Мюзикл', Mystery: 'Детектив',
  Romance: 'Мелодрама', 'Sci-Fi': 'Фантастика', Thriller: 'Триллер',
  War: 'Военный', Western: 'Вестерн',
}

const scoreFormat = new Intl.NumberFormat('ru-RU', {
  minimumFractionDigits: 1, maximumFractionDigits: 1,
})

export default function MovieCard({ movie, rank }: { movie: Movie; rank: number | null }) {
  const { release_year: year, average_rating: average, ratings_count: count } = movie
  const name = movie.title || 'Фильм №' + movie.movie_id
  const genres = (movie.genres ?? []).map(genre => genresRu[genre] ?? genre)

  return <li className="min-w-0">
    <div className="poster">
      <Cover variant={(movie.movie_id - 1) % 5}/>
      <span className="badge">
        {rank === null ? 'Моя оценка: ' + (movie.rating ?? '—') : '#' + rank}
      </span>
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
  </li>
}
