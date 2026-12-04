import russian from './ru';

type Locale = 'ru' | 'en';

export const locale = $state<{ current: Locale }>({ current: 'ru' });

export function setLocale(language: Locale): void {
  locale.current = language;
}

export function translate(message: string): string {
  if (locale.current === 'ru' && Object.hasOwn(russian, message)) {
    return russian[message as keyof typeof russian];
  }

  return message;
}
