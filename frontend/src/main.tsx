import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { createBrowserRouter, RouterProvider, ScrollRestoration } from 'react-router'
import App, { Collection } from './App'
import MoviePage from './MoviePage'
import './styles.css'

const client = new QueryClient({
  defaultOptions: { queries: { retry: false, staleTime: 60_000 } },
})

const router = createBrowserRouter([{
  element: <><App /><ScrollRestoration /></>,
  children: [
    { index: true, element: <Collection section="recommendations" /> },
    { path: 'history', element: <Collection section="history" /> },
    { path: 'movies/:id', element: <MoviePage demo={false} /> },
    { path: 'demo/movies/:id', element: <MoviePage demo /> },
  ],
}])

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </StrictMode>,
)
