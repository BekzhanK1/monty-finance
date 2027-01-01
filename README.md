# Monty

Монорепозиторий приложения **Monty**: трекер денег пары в Telegram — бюджеты, траты, аналитика, ввод голосом и через Siri. Веб-клиент на React, API на FastAPI.

Food, Journal и Wardrobe были здесь до 2026-12-19 и удалены за ненадобностью: их код — в истории git, таблицы `food_*`, `journal_*`, `wardrobe_*` пока остаются в БД.

Главный герой — котик **Monty**: он реагирует на состояние бюджета на главной, встречает на входе и в пустых экранах. Персонаж описан кодом в [`monty-frontend/src/brand/monty/art.ts`](monty-frontend/src/brand/monty/art.ts); GIF, PNG, анимированные SVG и аватар для бота лежат в [`brand/monty`](brand/monty/) и пересобираются командой `npm run brand:monty` в `monty-frontend`.

## Структура

| Каталог | Описание |
|---------|----------|
| [`monty-backend`](monty-backend/) | FastAPI, SQLAlchemy, фоновые задачи (APScheduler) |
| [`monty-frontend`](monty-frontend/) | Vite, React 19, TypeScript, Mantine, React Router |
| [`brand`](brand/) | Ассеты персонажа Monty (GIF, PNG, SVG, аватар) |
| [`docs`](docs/) | План Monty 2.0: [`redesign/plan.md`](docs/redesign/plan.md) |

### Backend

| Путь | Содержимое |
|------|------------|
| [`app/finance/`](monty-backend/app/finance/) | Бюджет, транзакции, категории, аналитика, цели, digest, настройки, auth |
| [`app/finance/models.py`](monty-backend/app/finance/models.py) | ORM: пользователи, транзакции, категории, бюджеты, история дня зарплаты, settings |
| [`app/finance/schemas.py`](monty-backend/app/finance/schemas.py) | Pydantic-схемы |
| [`app/finance/routers/`](monty-backend/app/finance/routers/) | HTTP-роутеры (`auth`, `transactions`, …) |
| [`app/finance/services/`](monty-backend/app/finance/services/) | Бизнес-логика, планировщик, digest, auth_service |
| [`app/core/`](monty-backend/app/core/) | Конфиг, БД engine, `get_db`, миграции при старте |
| [`app/middleware/`](monty-backend/app/middleware/) | JWT / текущий пользователь |
| [`app/models/__init__.py`](monty-backend/app/models/__init__.py) | Реэкспорт ORM для `Base.metadata` (Alembic) |

### Claude (MCP)

Монти — read-only MCP-сервер: Claude видит операции, бюджет и аналитику (не видит «Отложенные»).
Код: `monty-backend/app/mcp_server/`.

- Адрес: `{PUBLIC_API_URL}/mcp` (Streamable HTTP, stateless JSON). OAuth 2.1 с Dynamic Client
  Registration отдаёт MCP SDK; клиенты и токены лежат в `mcp_clients` / `mcp_tokens`, токены — только хэши.
- Вход: Монти → Настройки → Claude → «Получить код», код вводится на странице `/mcp/login`.
  Отозвать всё — там же, «Отключить Claude».
- Коды получают только redirect на `MCP_REDIRECT_HOSTS` (по умолчанию `claude.ai,claude.com`) и loopback
  для Claude Code: `claude mcp add --transport http monty https://api.monty.bekzhan.dev/mcp`.
- Инструменты: `get_transactions`, `get_period_summary`, `get_period_trends`, `get_today_budget`,
  `list_categories`.

## Frontend

| Путь | Содержимое |
|------|------------|
| [`src/services/http.ts`](monty-frontend/src/services/http.ts) | Axios-клиент и заголовок `Authorization` |
| [`src/services/finance.ts`](monty-frontend/src/services/finance.ts) | API finance (auth, транзакции, бюджеты, …) |
| [`src/services/index.ts`](monty-frontend/src/services/index.ts) | Сводный экспорт |
| [`src/features/finance/queries.ts`](monty-frontend/src/features/finance/queries.ts) | TanStack Query: ключи, хуки чтения и мутации с инвалидацией |
| [`src/features/voice/`](monty-frontend/src/features/voice/) | Голосовой ввод: запись (`useVoiceRecorder`), шторка подтверждения (`VoiceSheet`), `useVoiceInput()` |
| [`src/features/home/`](monty-frontend/src/features/home/), [`add/`](monty-frontend/src/features/add/), [`history/`](monty-frontend/src/features/history/) | Экраны Главная, Добавление, История; чистая логика (`summary.ts`, `amountExpression.ts`, `history.ts`) покрыта тестами |
| [`src/ui/`](monty-frontend/src/ui/) | Базовые компоненты: `AmountText`, `Section`, `ListRow`, `PageHeader`, `CategoryIcon`, `EmptyState`, форматтеры денег |
| [`src/theme/tokens.css`](monty-frontend/src/theme/tokens.css) | Дизайн-токены `--monty-*` поверх `--tg-theme-*` (тема Telegram), фоллбэки для светлой/тёмной |
| [`src/lib/telegram.ts`](monty-frontend/src/lib/telegram.ts) | Обёртка `Telegram.WebApp`: init, haptics, `BackButton`, синхронизация темы |
| [`src/api/index.ts`](monty-frontend/src/api/index.ts) | Реэкспорт из `services` для старых импортов `from '../api'` |
| [`src/theme/dashboardChrome.ts`](monty-frontend/src/theme/dashboardChrome.ts) | Хелперы для старых экранов: поверхности на токенах, пропсы модалок и шторок |

Новые экраны — в [`src/features/`](monty-frontend/src/features/); в [`src/pages/`](monty-frontend/src/pages/) остались вход и настройки уведомлений. Оболочка с таб-баром — [`src/features/shell/`](monty-frontend/src/features/shell/).

### UI: дизайн-система

Интерфейс следует теме Telegram: цвета — только через токены `var(--monty-*)` из [`tokens.css`](monty-frontend/src/theme/tokens.css) (фон, поверхность, текст, hint, акцент, разделители; деньги — `--monty-income`, `--monty-negative`, группы — `--monty-group-*`). Не хардкодьте цвета и градиенты и не ветвитесь по `colorScheme` — токены уже переключаются.

- **Страница:** `Container size="sm"` с `pb="var(--monty-page-pb)"` (таб-бар + safe area), заголовок — `PageHeader` (с `onBack` показывает нативную кнопку «Назад» Telegram).
- **Группы контента:** `Section` (заголовок-капсом + скруглённая поверхность) со строками `ListRow` / `TransactionRow`.
- **Суммы:** `AmountText` / `formatMoney` — табличные цифры, знак и цвет по типу операции.
- **Действия:** обычный `Button` (primary = акцент Telegram); шторки — `Drawer position="bottom"`.

Корневой [`Makefile`](Makefile) поднимает backend и frontend для локальной разработки.

## Требования

- **Node.js** (LTS) и npm — для фронтенда
- **Python 3.12+** — для бэкенда
- **PostgreSQL** — если `STAGE` не `DEV` (см. ниже)

## Backend

```bash
cd monty-backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Создайте файл `monty-backend/.env` (переменные читаются через `pydantic-settings`). Важные поля:

- `STAGE` — при значении **`DEV`** используется SQLite (`DEV_DATABASE_URL`), иначе PostgreSQL (`DATABASE_URL`)
- `DATABASE_URL`, `DEV_DATABASE_URL` — строки подключения к БД
- `JWT_SECRET_KEY` — секрет для JWT (в продакшене обязательно сменить)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `ALLOWED_TELEGRAM_IDS` и др. — по необходимости для Telegram (`TELEGRAM_CHAT_ID` — чат для напоминаний и сводок)
- **Фоновые задачи** ([`app/finance/services/scheduler.py`](monty-backend/app/finance/services/scheduler.py), часовой пояс **Asia/Almaty**): включаются, выключаются и переносятся по времени в **Настройки → Уведомления** (хранятся в таблице `settings`, расписание перестраивается сразу). По умолчанию: **09:00** — утренняя сводка (сколько можно потратить сегодня, темп бюджета, совет по шаблону); **22:00** — итоги дня (траты против дневного лимита, лимит на завтра; комментарий ИИ — опционально). Тексты сводок — шаблоны без ИИ ([`summary_messages.py`](monty-backend/app/finance/services/summary_messages.py)). Нужны `TELEGRAM_BOT_TOKEN` и `TELEGRAM_CHAT_ID`.

**Миграции БД** — Alembic ([`monty-backend/migrations`](monty-backend/migrations/)). При старте API выполняется `alembic upgrade head` ([`app/core/migrations.py`](monty-backend/app/core/migrations.py)). База без таблицы `alembic_version` (времён `create_all`) больше не поддерживается: старт падает с понятной ошибкой. Новая миграция после изменения моделей:

```bash
cd monty-backend && .venv/bin/alembic revision --autogenerate -m "что изменилось"
```

**Отложенные (скрытые) расходы** — `GET/POST /transactions/hidden`, `PATCH/DELETE /transactions/hidden/{id}`, `POST /transactions/hidden/{id}/reveal`. Скрытый расход не виден никому (история, бюджеты, аналитика, дайджест, Telegram), пока автор его не раскроет; после раскрытия становится обычным на дату покупки. Исключение делает глобальный фильтр сессии в [`models.py`](monty-backend/app/finance/models.py) — новые запросы к `Transaction` защищены автоматически; увидеть скрытые можно только с `execution_options(include_hidden=True)`. В приложении экран открывается пятью быстрыми нажатиями на заголовок «Настройки».

**Выписки Kaspi Gold и Freedom** — `POST /statements/parse` (JWT, multipart: `bank` = `kaspi`/`freedom`, `file` — PDF на русском) → новые операции с подсказками категорий, ничего не сохраняется; `POST /statements/import` — сохранить решения. Разбор без LLM ([`bank_statement.py`](monty-backend/app/finance/services/bank_statement.py) и модуль на каждый банк): если операции не сходятся с итогами самой выписки, файл не принимается. Операции Freedom в валюте пересчитываются в тенге по курсу, который следует из итогов самой выписки (курс банка на день выписки); исходная сумма остаётся в названии, например `(23.20 USD)`, и по ней отсекаются повторы. LLM получает только названия магазинов без подобранной категории. Повторы отсекает таблица `statement_operations`. Операции раньше `STATEMENT_IMPORT_SINCE` (по умолчанию `2026-12-23`) пропускаются: до этого дня траты вносили вручную. Экран — [`src/features/statement/`](monty-frontend/src/features/statement/), вход из «Настроек». Настоящие выписки не коммитить.

**Выписка через бота** ([`telegram_statements.py`](monty-backend/app/finance/services/telegram_statements.py)) — PDF, отправленный боту в личный чат, разбирается сразу; ответ — сводка и кнопка «Записать всё», а если есть что-то новое, возврат или возможный дубль — только «Разобрать» в приложении. Сервер файл не хранит: он остаётся в чате Telegram и берётся по `file_id`. Пока выписка не записана, её `file_id` лежит в `pending_statements`: приложение само открывает разбор при каждом запуске, а начатый разбор продолжается с той же карточки (выборы хранятся на телефоне). При старте (кроме `STAGE=DEV`) API сам регистрирует webhook `{PUBLIC_API_URL}/telegram/webhook`; если у бота уже стоит чужой webhook, он не трогается. Кнопки открывают `PUBLIC_APP_URL`. В среду и воскресенье в 20:00 бот напоминает о выписках старше суток (не зависит от `NOTIFICATIONS_ENABLED`).

**Разбор карточками** ([`ReviewDeck.tsx`](monty-frontend/src/features/statement/ReviewDeck.tsx)) — одна карточка на продавца: вправо — засчитать, влево — не учитывать, тап по категории — засчитать в неё. Показываются только операции с `review`: незнакомые, угаданные LLM, переводы людям (всегда, прошлая категория — только подсказка), возвраты и похожие на ручную запись (тот же день, сумма и направление). Категория и своё название берутся из последней операции с тем же названием в выписке, поэтому правка в Истории действует на следующие. Если платили за всех, в разборе можно указать свою часть (`share`): в бюджет идёт она, а сумма из выписки остаётся в `statement_operations`, и при следующей загрузке операция узнаётся. Банки пишут одного продавца по-разному, поэтому разметка у каждого своя.

**Голосовой ввод** — `POST /voice/parse` (JWT, multipart: `audio` или `text`) → транскрипция `gpt-4o-mini-transcribe` → общий парсер [`expense_parser.py`](monty-backend/app/finance/services/expense_parser.py) (его же использует Siri) → черновики; сохранение подтверждённых — `POST /transactions/bulk`. Нужен `OPENAI_API_KEY`.

Тесты backend:

```bash
cd monty-backend && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/pytest
```

Запуск API (порт **8000**):

```bash
make backend-run
# или: cd monty-backend && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Документация OpenAPI: `http://localhost:8000/docs`

## Frontend

```bash
cd monty-frontend
npm install
```

По умолчанию клиент ходит на `http://localhost:8000`. Чтобы указать другой API:

```bash
# monty-frontend/.env.local
VITE_API_URL=https://your-api.example.com
```

Запуск dev-сервера:

```bash
make frontend-run
# или: cd monty-frontend && npm run dev
```

Сборка и тесты:

```bash
cd monty-frontend && npm run build
cd monty-frontend && npm test
```

## Разработка

Запустите backend и frontend в двух терминалах из корня репозитория:

```bash
make backend-run
make frontend-run
```

Дополнительно см. [`monty-frontend/README.md`](monty-frontend/README.md).
test
