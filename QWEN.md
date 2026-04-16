# EasyDownloader — Telegram Bot для скачивания видео

## Project Overview

**EasyDownloader** — это Telegram-бот на базе **aiogram 3.x**, позволяющий пользователям скачивать видео с **YouTube** и **VK Video** в форматах **MP4** (видео) и **MP3** (аудио). Бот поддерживает выбор качества видео, сохраняет историю скачиваний в SQLite, собирает обратную связь и проводит опросы пользователей.

### Ключевые возможности

- Скачивание видео по ссылке (YouTube, VK Video)
- Выбор формата: MP4 (видео) или MP3 (аудио)
- Выбор качества видео (1080p, 720p, 480p и т.д.)
- Отправка файлов через Telegram Bot API (до 2 ГБ при использовании локального Bot API Server)
- Сохранение истории скачиваний в SQLite
- Система обратной связи (feedback)
- Опрос пользователей (3-вопросный survey)
- Поддержка Docker для локального Telegram Bot API Server

### Архитектура

Проект следует модульной архитектуре с чётким разделением ответственности:

```
EasyDownloader/
├── main.py                  # Точка входа: инициализация бота, диспетчера, файлового сервера
├── config.py                # Настройки через dataclass + python-dotenv
├── requirements.txt         # Python-зависимости
├── .env                     # Переменные окружения (BOT_TOKEN, порты, API credentials)
├── docker-compose.botapi.yml # Docker-композит для локального Telegram Bot API Server
│
├── handlers/                # Обработчики сообщений и callback-запросов
│   ├── download.py          # Основной flow скачивания (URL → формат → качество → скачивание)
│   ├── downloaded.py        # Обработчик скачанных файлов
│   ├── feedback.py          # Обработка отзывов
│   └── survey.py            # Проведение опроса (3 вопроса)
│
├── services/                # Бизнес-логика
│   ├── download_service.py  # Скачивание, отправка файлов, сохранение в БД
│   ├── content_service.py   # Работа с контентом
│   ├── feedbackservice.py   # Обработка отзывов
│   └── survey_service.py    # Обработка опросов
│
├── middlewares/             # Промежуточные обработчики
│   ├── db.py                # Внедрение сессии SQLAlchemy
│   ├── user.py              # Внедрение ID пользователя из БД
│   └── service.py           # Внедрение сервисов
│
├── database/                # Работа с базой данных
│   ├── database.py          # Инициализация SQLAlchemy engine + session maker
│   ├── models/              # SQLAlchemy модели
│   │   ├── user_model.py       # Пользователи (telegram_id, username, first_name)
│   │   ├── content_model.py    # Скачанные файлы (file_id, name, format, quality, url)
│   │   ├── feedback_model.py   # Отзывы
│   │   └── survey_model.py     # Результаты опросов
│   └── repositories/        # Репозитории для CRUD-операций
│       ├── user_repository.py
│       ├── content_repository.py
│       ├── feedback_repository.py
│       └── survey_repository.py
│
├── states/                  # FSM-состояния для aiogram
│   ├── download_states.py   # waiting_for_url, waiting_for_format, waiting_for_quality
│   ├── feedback_states.py   # waiting_for_feedback
│   └── survey_states.py     # waiting_for_q1, waiting_for_q2, waiting_for_q3
│
├── keyboards/               # Inline-клавиатуры
│   ├── menu.py              # Главное меню
│   ├── formats.py           # Выбор формата (MP4/MP3)
│   ├── qualities.py         # Выбор качества
│   └── survey.py            # Клавиатура опроса
│
├── utils/                   # Утилиты
│   ├── downloader.py        # Обёртка над yt-dlp для скачивания
│   └── qualities.py         # Утилиты для работы с качествами видео
│
├── downloads/               # Директория для временно сохранённых файлов
└── venv/                    # Виртуальное окружение Python
```

## Технологии

| Технология | Назначение |
|---|---|
| **Python 3.13+** | Язык программирования |
| **aiogram 3.x** | Фреймворк для Telegram Bot API |
| **yt-dlp** | Скачивание видео с YouTube/VK Video |
| **SQLAlchemy 2.x** | ORM для работы с БД |
| **aiosqlite** | Асинхронный драйвер SQLite |
| **python-dotenv** | Загрузка переменных окружения из .env |
| **aiohttp** | Встроенный файловый сервер для отдачи скачанных файлов |
| **Docker** | Локальный Telegram Bot API Server (для файлов до 2 ГБ) |

## Building and Running

### Предварительные требования

- Python 3.13+
- Виртуальное окружение: `python -m venv venv`
- Установите зависимости: `pip install -r requirements.txt`
- **FFmpeg** должен быть установлен в системе (требуется yt-dlp для конвертации в MP3)

### Настройка

1. Скопируйте `.env` и заполните реальные значения:
   ```env
   BOT_TOKEN=ваш_токен_от_BotFather
   LOCAL_BOT_API_URL=http://localhost:8081   # Раскомментируйте для локального Bot API
   EXTERNAL_BASE_URL=http://ваш_домен:8088   # URL для ссылок на файлы
   FILE_SERVER_PORT=8088
   TELEGRAM_API_ID=ваш_api_id
   TELEGRAM_API_HASH=ваш_api_hash
   ```

2. (Опционально) Запустите локальный Telegram Bot API Server через Docker:
   ```bash
   docker-compose -f docker-compose.botapi.yml up -d
   ```

### Запуск бота

```bash
python main.py
```

Бот запустит:
- Поллинг обнов от Telegram API
- Встроенный файловый сервер на `FILE_SERVER_PORT` (по умолчанию 8088) для отдачи файлов по URL `/files/<name>`

### Структура команд

- `/start` — Главное меню с кнопками: скачать видео, оставить отзыв, пройти опрос
- `/cancel` — Отмена текущего FSM-состояния

## Development Conventions

### Стиль кода

- **Асинхронный Python**: все I/O операции используют `async/await`
- **Dataclasses** для DTO и настроек (`config.py`, `DownloadResult`, `VideoInfo`)
- **Типизация**: используются type hints (`Mapped`, `Optional`, `tuple[bool, str]`)
- **Логирование**: стандартный `logging` с форматом `%(asctime)s | %(levelname)s | %(name)s | %(message)s`
- **Разделение ответственности**: handlers → services → repositories → models

### FSM-паттерн (aiogram)

- Каждое действие (download, feedback, survey) имеет свой `StatesGroup`
- Переходы между состояниями через callback-запросы и сообщения
- Состояния сбрасываются (`state.clear()`) после завершения операции

### Middleware-паттерн

- `DatabaseMiddleware` — внедряет `AsyncSession` в данные обработчика
- `UserMiddleware` — внедряет `db_user_id` (ID пользователя из БД)
- `ServiceMiddleware` — внедряет экземпляры сервисов

### Обработка ошибок

- Сервисы возвращают `Optional[Result]` или `tuple[bool, str]` для индикации успеха/ошибки
- В хендлерах оборачиваются в `try/except` с логированием
- Пользователю отображаются понятные сообщения об ошибках с эмодзи

### yt-dlp

- Скачивание выполняется в отдельном потоке через `asyncio.get_running_loop().run_in_executor()`
- Опции: `quiet`, `no_warnings`, `noplaylist`, `restrictfilenames`, `retries=3`
- Для MP3 используется постпроцессор `FFmpegExtractAudio`
