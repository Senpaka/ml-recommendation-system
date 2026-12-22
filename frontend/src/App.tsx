import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router'
import { ArrowRight, ChevronDown, Clapperboard, UserRound, X } from 'lucide-react'
import { getMovies, type Language, type Section } from './api'
import { locale, type Locale, useViewer } from './locale'
import { Landscape } from './Artwork'
import { MovieGrid } from './MovieCard'

function ProfilePicker({ user, select, t }: { t: Locale['t']; user: string; select: (id: string) => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [error, setError] = useState(false)

  function choose(id: string) {
    select(id)
    dialog.current?.close()
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const id = String(new FormData(event.currentTarget).get('id')).trim()
    if (!/^[1-9]\d{0,18}$/.test(id) || BigInt(id) > 9223372036854775807n) {
      setError(true)
      return
    }
    choose(id)
  }

  return <>
    <button className="profile" onClick={() => {
      setError(false)
      dialog.current?.showModal()
    }}>
      <UserRound size={17} />
      <span className="truncate">{user === 'demo'
        ? <>
          <span className="max-[480px]:hidden">{t('Демопрофиль', 'Demo profile')}</span>
          <span className="min-[480px]:hidden">{t('Демо', 'Demo')}</span>
        </>
        : 'ID ' + user}</span>
      <ChevronDown size={16} />
    </button>
    <dialog ref={dialog} aria-labelledby="profile-title">
      <button className="absolute right-5 top-5" aria-label={t('Закрыть', 'Close')} onClick={() => dialog.current?.close()}><X /></button>
      <h2 id="profile-title">{t('Выбор профиля', 'Choose profile')}</h2>
      <form onSubmit={submit} className="mt-6 grid gap-3">
        <label htmlFor="id">{t('ID пользователя MovieLens', 'MovieLens user ID')}</label>
        <input id="id" name="id" inputMode="numeric" placeholder={t('Например, 234', 'e.g. 234')} maxLength={19}
          onChange={() => setError(false)} autoFocus />
        {error && <p role="alert" className="text-rose-300">
          {t('Введите целый ID от 1 до 9223372036854775807.', 'Enter an integer ID from 1 to 9223372036854775807.')}
        </p>}
        <button className="primary">{t('Открыть профиль', 'Open profile')} <ArrowRight size={18}/></button>
      </form>
      <button className="mt-5 w-full text-violet-200" onClick={() => choose('demo')}>{t('Посмотреть демопример', 'Try demo profile')}</button>
    </dialog>
  </>
}

export default function App() {
  const [user, setUser] = useState(() => sessionStorage.getItem('kadr.profile') ?? 'demo')
  const [language, setLanguage] = useState<Language>(() =>
    localStorage.getItem('kadr.language') === 'en-US' ? 'en-US' : 'ru-RU')
  const labels = useMemo(() => locale(language), [language])
  const { t } = labels
  useEffect(() => {
    document.documentElement.lang = language
    localStorage.setItem('kadr.language', language)
  }, [language])
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const client = useQueryClient()

  return <div className="shell">
    <header>
      <Link to="/" className="brand"><Clapperboard size={29} strokeWidth={2.5}/>Кадр</Link>
      <nav aria-label={t('Фильмы', 'Movies')}>
        <NavLink to="/">{t('Подборка', 'For you')}</NavLink>
        <NavLink to="/history">{t('История оценок', 'Rating history')}</NavLink>
      </nav>
      <div className="language" role="group" aria-label={t('Язык', 'Language')}>
        {(['ru-RU', 'en-US'] as const).map(code =>
          <button key={code} aria-pressed={language === code} onClick={() => setLanguage(code)}>
            {code === 'ru-RU' ? 'RU' : 'EN'}
          </button>)}
      </div>
      <ProfilePicker t={t} user={user} select={id => {
        if (id === user) void client.invalidateQueries({ queryKey: ['movies', user] })
        sessionStorage.setItem('kadr.profile', id)
        setUser(id)
        if (pathname !== '/history') void navigate('/')
      }}/>
    </header>
    <main><Outlet context={{ ...labels, user }} /></main>
  </div>
}

export function Collection({ section }: { section: Section }) {
  const { user, language, t } = useViewer()
  const history = section === 'history'
  const query = useQuery({
    queryKey: ['movies', user, section, language],
    queryFn: ({ signal }) => getMovies(user, section, language, signal),
  })

  return <>
      <title>{history ? t('История оценок — Кадр', 'Rating history — Кадр') : t('Кадр — рекомендации фильмов', 'Кадр — Movie recommendations')}</title>
      <section className="hero">
        <Landscape />
        <div className="relative">
          <p className="eyebrow">{user === 'demo' ? t('Деморежим', 'Demo mode') : t('Профиль №', 'Profile #') + user}</p>
          <h1>{history ? t('Ваши оценки', 'Your ratings') : t('Кино для вас', 'Movies for you')}</h1>
          <p>{user === 'demo'
            ? history
              ? t('Выберите профиль по ID, чтобы увидеть свои оценки.', 'Enter a profile ID to see your ratings.')
              : t('Выберите профиль по ID, чтобы увидеть личную подборку.', 'Enter a profile ID for personal recommendations.')
            : history
              ? t('Здесь собраны последние 20 оценённых фильмов.', 'Your 20 most recently rated movies.')
              : t('Подборка на основе ваших оценок.', 'Recommendations based on your ratings.')}</p>
        </div>
      </section>
      <h2 className="mt-9 mb-5">{history ? t('Недавно оценённые', 'Recently rated') : t('Рекомендуем посмотреть', 'Recommended for you')}</h2>
      {query.isPending ? <p role="status">{t('Загружаем фильмы…', 'Loading movies…')}</p>
        : query.isError ? <div role="alert" className="grid justify-items-start gap-4">
          {query.error.message}
          <button className="primary" onClick={() => query.refetch()}>{t('Повторить', 'Retry')}</button>
        </div>
        : !query.data.length ? <p role="status">{history ? t('Пока нет оценок.', 'No ratings yet.') : t('Для этого профиля пока нет рекомендаций.', 'No recommendations yet for this profile.')}</p>
        : <MovieGrid movies={query.data} demo={user === 'demo'} section={section} />}
  </>
}
