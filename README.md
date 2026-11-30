# kkv1t

Главная страница показывает ник `kkv1t` со ссылкой на Twitch. При открытии страницы приложение записывает IP-адрес и время посещения в SQLite. Журнал `/journal` показывает сначала новые записи и использует время Екатеринбурга (UTC+5).

## Запуск на компьютере

Распакуй архив, открой терминал в папке с `app.py` и выполни команды.

```sh
python -m pip install -r requirements.txt
python app.py
```

Открой `http://127.0.0.1:8080`. Чтобы открыть журнал, задай `JOURNAL_PASSWORD` в окружении перед запуском `app.py`. В PowerShell это `$env:JOURNAL_PASSWORD = 'твой-длинный-случайный-пароль'`. Логин `admin`, адрес `http://127.0.0.1:8080/journal`.

## Railway

1. Загрузи содержимое распакованного архива в сервис Railway, например командой `railway up` из папки с `app.py` в привязанном проекте. Сервис прочитает команду запуска из `railway.toml`.
2. В Variables добавь `JOURNAL_PASSWORD` с длинным случайным паролем.
3. Подключи Volume к сервису и задай путь монтирования `/data`. Тогда `visits.sqlite3` сохранится при новых деплоях. Без Volume база находится в файловой системе контейнера.
4. В настройках сервиса выбери Public Networking → Generate Domain. Главная страница доступна по выданному HTTPS-адресу. Для журнала добавь `/journal` к этому адресу, введи логин `admin` и пароль из Variables.

[IP-адрес запроса в Railway](https://docs.railway.com/networking/public-networking/specs-and-limits) · [Настройка Volume](https://docs.railway.com/volumes) · [Загрузка из CLI](https://docs.railway.com/cli/deploying)
