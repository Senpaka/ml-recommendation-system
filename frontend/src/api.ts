export type Section = 'recommendations' | 'history'
export type Movie = {
  movie_id: number
  title: string | null
  release_year: number | null
  genres: string[]
  average_rating: number | null
  ratings_count: number
  rating?: number | null
}

// Демонстрационные данные доступны только при выборе демопрофиля.
// Оценки и число голосов в деморежиме условные.
type DemoRow = [title: string, year: number, genres: string[], average: number, count: number, rating?: number]
const demo: Record<Section, DemoRow[]> = {
  recommendations: [
    ['Interstellar', 2014, ['Sci-Fi', 'Adventure'], 4.6, 1240],
    ['The Grand Budapest Hotel', 2014, ['Comedy', 'Drama'], 4.3, 812],
    ['Drive', 2011, ['Crime', 'Drama'], 4.1, 934],
    ['Arrival', 2016, ['Sci-Fi', 'Drama'], 4.4, 1152],
    ['The Lighthouse', 2019, ['Horror', 'Drama'], 3.9, 458],
    ['Moon', 2009, ['Sci-Fi', 'Drama'], 4.2, 570],
    ['The Fall', 2006, ['Adventure', 'Fantasy'], 4.1, 340],
    ['Lost in Translation', 2003, ['Drama', 'Romance'], 4.2, 723],
    ['Solaris', 1972, ['Sci-Fi', 'Drama'], 4.5, 394],
    ['Shutter Island', 2010, ['Mystery', 'Thriller'], 4.4, 1385],
  ],
  history: [
    ['Blade Runner', 1982, ['Sci-Fi', 'Thriller'], 4.3, 1102, 5],
    ['Amélie', 2001, ['Comedy', 'Romance'], 4.2, 715, 4],
    ['Heat', 1995, ['Crime', 'Action'], 4.1, 833, 4],
    ['Contact', 1997, ['Sci-Fi', 'Drama'], 4.0, 489, 5],
    ['The Truman Show', 1998, ['Comedy', 'Drama'], 4.5, 1431, 3],
  ],
}

export async function getMovies(
  userId: string, section: Section, signal: AbortSignal,
): Promise<Movie[]> {
  if (userId === 'demo') {
    return demo[section].map(([title, release_year, genres, average_rating, ratings_count, rating], index) => ({
      title, release_year, genres, average_rating, ratings_count, rating,
      movie_id: index + (section === 'history' ? 11 : 1),
    }))
  }

  const path = section === 'history'
    ? '/api/profile/' + userId + '/history'
    : '/api/recommendations/' + userId + '?k=10'

  const response = await fetch(path, { signal })
  if (response.status === 404) throw new Error('Пользователь не найден. Проверьте ID.')
  if (!response.ok) throw new Error('Не удалось получить данные. Проверьте, запущен ли API.')
  return response.json()
}
