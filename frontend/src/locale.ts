import { useOutletContext } from 'react-router'
import type { Language } from './api'

export function locale(language: Language) {
  const ru = language === 'ru-RU'
  return {
    language,
    ru,
    t: (russian: string, english: string) => ru ? russian : english,
    score: new Intl.NumberFormat(language, { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
    number: new Intl.NumberFormat(language),
    votes: new Intl.PluralRules(language),
  }
}

export type Locale = ReturnType<typeof locale>

export function useViewer() {
  return useOutletContext<Locale & { user: string }>()
}
