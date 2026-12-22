export type Language = 'ru-RU' | 'en-US'
export type Section = 'recommendations' | 'history'
export type Movie = {
  movie_id: number
  title: string
  original_title: string | null
  poster_path: string | null
  release_year: number | null
  genres: string[]
  average_rating: number | null
  ratings_count: number
  rating?: number | null
}

// Демонстрационные данные доступны только при выборе демопрофиля.
// Оценки и число голосов в деморежиме условные.
type DemoRow = [ru: string, en: string, year: number, genres: string[], average: number, count: number, rating?: number]
const demo: Record<Section, DemoRow[]> = {
  recommendations: [
    ['Интерстеллар', 'Interstellar', 2014, ['Sci-Fi', 'Adventure'], 4.6, 1240],
    ['Отель «Гранд Будапешт»', 'The Grand Budapest Hotel', 2014, ['Comedy', 'Drama'], 4.3, 812],
    ['Драйв', 'Drive', 2011, ['Crime', 'Drama'], 4.1, 934],
    ['Прибытие', 'Arrival', 2016, ['Sci-Fi', 'Drama'], 4.4, 1152],
    ['Маяк', 'The Lighthouse', 2019, ['Horror', 'Drama'], 3.9, 458],
    ['Луна 2112', 'Moon', 2009, ['Sci-Fi', 'Drama'], 4.2, 570],
    ['Запределье', 'The Fall', 2006, ['Adventure', 'Fantasy'], 4.1, 340],
    ['Трудности перевода', 'Lost in Translation', 2003, ['Drama', 'Romance'], 4.2, 723],
    ['Солярис', 'Solaris', 1972, ['Sci-Fi', 'Drama'], 4.5, 394],
    ['Остров проклятых', 'Shutter Island', 2010, ['Mystery', 'Thriller'], 4.4, 1385],
  ],
  history: [
    ['Бегущий по лезвию', 'Blade Runner', 1982, ['Sci-Fi', 'Thriller'], 4.3, 1102, 5],
    ['Амели', 'Amélie', 2001, ['Comedy', 'Romance'], 4.2, 715, 4],
    ['Схватка', 'Heat', 1995, ['Crime', 'Action'], 4.1, 833, 4],
    ['Контакт', 'Contact', 1997, ['Sci-Fi', 'Drama'], 4.0, 489, 5],
    ['Шоу Трумана', 'The Truman Show', 1998, ['Comedy', 'Drama'], 4.5, 1431, 3],
  ],
}

export async function getMovies(
  userId: string, section: Section, language: Language, signal: AbortSignal,
): Promise<Movie[]> {
  if (userId === 'demo') {
    return demo[section].map(([ru, en, release_year, genres, average_rating, ratings_count, rating], index) => ({
      title: language === 'ru-RU' ? ru : en,
      original_title: null, poster_path: null,
      release_year, genres, average_rating, ratings_count, rating,
      movie_id: index + (section === 'history' ? 11 : 1),
    }))
  }

  const path = section === 'history'
    ? '/api/profile/' + userId + '/history'
    : '/api/recommendations/' + userId + '?k=10'

  return request(path, language, signal, language === 'ru-RU'
    ? 'Пользователь не найден. Проверьте ID.' : 'User not found. Check the ID.')
}

async function request<T>(path: string, language: Language, signal: AbortSignal, missing: string): Promise<T> {
  const url = new URL(path, window.location.origin)
  url.searchParams.set('language', language)
  let response: Response
  try {
    response = await fetch(url, { signal })
  } catch (error) {
    if (signal.aborted) throw error
    throw connectionError(language)
  }
  if (response.status === 404) throw new Error(missing)
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
    throw connectionError(language)
  }
  return response.json()
}

function connectionError(language: Language) {
  return new Error(language === 'ru-RU'
    ? 'Не удалось получить данные. Проверьте подключение к API.'
    : 'Could not load data. Check your API connection.')
}

export type MovieDetails = Movie & {
  rating_dist: number[]
  overview: string | null
  tagline: string | null
  backdrop_path: string | null
  runtime: number | null
  tmdb_id: number | null
  imdb_id: string | null
  tmdb_vote_average: number | null
  tmdb_vote_count: number | null
  trailer_key: string | null
}

async function demoCatalog(language: Language, signal: AbortSignal) {
  const lists = await Promise.all([
    getMovies('demo', 'recommendations', language, signal),
    getMovies('demo', 'history', language, signal),
  ])
  return lists.flat()
}

export async function getMovie(id: string, demoMode: boolean, language: Language, signal: AbortSignal): Promise<MovieDetails> {
  const missing = language === 'ru-RU' ? 'Фильм не найден.' : 'Movie not found.'
  if (!demoMode) return request('/api/movies/' + id, language, signal, missing)
  const movie = (await demoCatalog(language, signal)).find(item => item.movie_id === Number(id))
  if (!movie) throw new Error(missing)

  // В деморежиме подбираем целые частоты, сохраняя общее число и среднюю оценку.
  const n = movie.ratings_count
  const [one, two, three] = [0.01, 0.02, 0.09].map(share => Math.round(n * share))
  const five = Math.round(n * ((movie.average_rating ?? 4) - 4)) + 3 * one + 2 * two + three
  const four = n - one - two - three - five
  return {
    ...movie, rating_dist: [one, two, three, four, five],
    overview: null, tagline: null, backdrop_path: null, runtime: null,
    tmdb_id: null, imdb_id: null, tmdb_vote_average: null, tmdb_vote_count: null, trailer_key: null,
  }
}

export async function getSimilar(movie: Movie, demoMode: boolean, language: Language, signal: AbortSignal): Promise<Movie[]> {
  if (!demoMode) {
    return request('/api/movies/' + movie.movie_id + '/similar?k=10', language, signal,
      language === 'ru-RU' ? 'Фильм не найден.' : 'Movie not found.')
  }
  const overlap = (item: Movie) => item.genres.filter(g => movie.genres.includes(g)).length
  return (await demoCatalog(language, signal))
    .filter(item => item.movie_id !== movie.movie_id && overlap(item) > 0)
    .sort((a, b) => overlap(b) - overlap(a))
    .slice(0, 5)
}
