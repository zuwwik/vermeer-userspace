# Общий Home и отдельные настройки

В обеих системах UID/GID пользователя должны совпадать. Создавайте аккаунты
самостоятельно с выбранным одинаковым UID; Nura использует 10000, но это не
обязательное значение для новой установки. Домашние документы можно разделять,
а настройки каждой ОС размещать в отдельных каталогах:

```sh
export XDG_CONFIG_HOME="$HOME/.systems/gentoo-desktop/config"
export XDG_CACHE_HOME="$HOME/.systems/gentoo-desktop/cache"
export XDG_DATA_HOME="$HOME/.systems/gentoo-desktop/data"
export XDG_STATE_HOME="$HOME/.systems/gentoo-desktop/state"
```

Для Mobile замените `gentoo-desktop` на `gentoo-mobile`. Создайте каталоги и задайте
переменные до старта графической сессии через её штатный механизм окружения.
Не рассчитывайте, что `.bashrc` используется display manager. Проверяйте
`systemctl --user show-environment` и окружение реального compositor.

XDG не изолирует программы, которые используют фиксированные `~/.mozilla`,
`~/.var/app` или иные пути. Для них нужны разные профили приложения либо
проверенные bind mounts на отдельные подкаталоги ОС **до запуска сессии**.
Не используйте один профиль браузера из разных несовместимых версий одновременно.
Flatpak runtime/repo можно разделять, app data и секреты разделяйте осознанно.
