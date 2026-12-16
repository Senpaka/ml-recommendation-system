import { useRef, useState, type FormEvent } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, NavLink, Outlet, useLocation, useNavigate, useOutletContext } from 'react-router'
import { ArrowRight, ChevronDown, Clapperboard, UserRound, X } from 'lucide-react'
import { getMovies, type Section } from './api'
import { Landscape } from './Artwork'
import { MovieGrid } from './MovieCard'

function ProfilePicker({ user, select }: { user: string; select: (id: string) => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [error, setError] = useState('')

  function choose(id: string) {
    select(id)
    dialog.current?.close()
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const id = String(new FormData(event.currentTarget).get('id')).trim()
    if (!/^[1-9]\d{0,18}$/.test(id) || BigInt(id) > 9223372036854775807n) {
      setError('Введите целый положительный ID от 1 до 9223372036854775807.')
      return
    }
    choose(id)
  }

  return <>
    <button className="profile" onClick={() => {
      setError('')
      dialog.current?.showModal()
    }}>
      <UserRound size={17} />
      <span className="truncate">{user === 'demo' ? 'Демопрофиль' : 'ID ' + user}</span>
      <ChevronDown size={16} />
    </button>
    <dialog ref={dialog} aria-labelledby="profile-title">
      <button className="absolute right-5 top-5" aria-label="Закрыть" onClick={() => dialog.current?.close()}><X /></button>
      <h2 id="profile-title">Выбор профиля</h2>
      <form onSubmit={submit} className="mt-6 grid gap-3">
        <label htmlFor="id">ID пользователя MovieLens</label>
        <input id="id" name="id" inputMode="numeric" placeholder="Например, 234" maxLength={19}
          onChange={() => setError('')} autoFocus />
        {error && <p role="alert" className="text-rose-300">{error}</p>}
        <button className="primary">Открыть профиль <ArrowRight size={18}/></button>
      </form>
      <button className="mt-5 w-full text-violet-200" onClick={() => choose('demo')}>Посмотреть демопример</button>
    </dialog>
  </>
}

export default function App() {
  const [user, setUser] = useState(() => sessionStorage.getItem('kadr.profile') ?? 'demo')
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const client = useQueryClient()

  return <div className="shell">
    <header>
      <Link to="/" className="brand"><Clapperboard size={29} strokeWidth={2.5}/>Кадр</Link>
      <nav aria-label="Фильмы">
        <NavLink to="/">Подборка</NavLink>
        <NavLink to="/history">История оценок</NavLink>
      </nav>
      <ProfilePicker user={user} select={id => {
        if (id === user) void client.invalidateQueries({ queryKey: ['movies', user] })
        sessionStorage.setItem('kadr.profile', id)
        setUser(id)
        if (pathname !== '/history') void navigate('/')
      }}/>
    </header>
    <main><Outlet context={user} /></main>
  </div>
}

export function Collection({ section }: { section: Section }) {
  const user = useOutletContext<string>()
  const history = section === 'history'
  const query = useQuery({
    queryKey: ['movies', user, section],
    queryFn: ({ signal }) => getMovies(user, section, signal),
  })

  return <>
      <title>{history ? 'История оценок — Кадр' : 'Кадр — рекомендации фильмов'}</title>
      <section className="hero">
        <Landscape />
        <div className="relative">
          <p className="eyebrow">{user === 'demo' ? 'Деморежим' : 'Профиль №' + user}</p>
          <h1>{history ? 'Ваши оценки' : 'Кино для вас'}</h1>
          <p>{user === 'demo'
            ? 'Выберите профиль по ID, чтобы увидеть ' + (history ? 'свои оценки.' : 'личную подборку.')
            : history ? 'Здесь собраны последние 20 оценённых фильмов.' : 'Подборка на основе ваших оценок.'}</p>
        </div>
      </section>
      <h2 className="mt-9 mb-5">{history ? 'Недавно оценённые' : 'Рекомендуем посмотреть'}</h2>
      {query.isPending ? <p role="status">Загружаем фильмы…</p>
        : query.isError ? <div role="alert" className="grid justify-items-start gap-4">
          {query.error.message}
          <button className="primary" onClick={() => query.refetch()}>Повторить</button>
        </div>
        : !query.data.length ? <p role="status">{history ? 'Пока нет оценок.' : 'Для этого профиля пока нет рекомендаций.'}</p>
        : <MovieGrid movies={query.data} demo={user === 'demo'} section={section} />}
  </>
}
