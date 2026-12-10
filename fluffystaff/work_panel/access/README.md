# Подключение доступа из OLYMPTEAMMAINBOT

Модуль `checker.py` проверяет право по числовому Telegram ID. FluffyStaff запрашивает его при открытии главного меню и ещё раз при входе в панель воркера.

## Как выдать доступ по ID

Выполните из папки `FluffyStaff` в PowerShell после запуска PostgreSQL и применения миграций.

```powershell
.\.venv\Scripts\python.exe -m fluffystaff.work_panel.access.manage grant 123456789
.\.venv\Scripts\python.exe -m fluffystaff.work_panel.access.manage revoke 123456789
.\.venv\Scripts\python.exe -m fluffystaff.work_panel.access.manage list
```

`grant` выдаёт доступ, `revoke` отзывает, `list` показывает ID, добавленные через команду. Изменения хранятся в PostgreSQL и вступают в силу сразу. Пользователь обновляет кнопку командой `/menu`. Если этот ID также прописан в `WORKER_IDS` в `.env`, удалите его оттуда и перезапустите бота для полного отзыва.

## Что сделать разработчику OLYMPTEAMMAINBOT

1. Добавить в бэкенд OLYMPTEAMMAINBOT HTTPS-метод. Подойдёт `GET /internal/worker-membership?telegram_id=123456789`. Метод проверяет переданный ID в базе OLYMPTEAMMAINBOT.
2. Проверять заголовок `Authorization: Bearer <ключ>`. Используйте отдельный ключ для этой интеграции.
3. Возвращать HTTP 200 и JSON `{"is_member": true}`, если пользователь есть в нужном списке. Для остальных возвращать HTTP 200 и `{"is_member": false}`. При сбое базы возвращать ошибку HTTP. Во всех ответах достаточно одного признака членства.

Если у OLYMPTEAMMAINBOT уже есть метод с другим форматом, поменяйте только запрос и разбор ответа в `WorkerAccess.is_worker()` в `checker.py`.

## Что настроить во FluffyStaff

Заполните переменные в локальном `.env` рядом с `requirements.txt`.

```dotenv
WORKER_API_URL=https://team.example.com/internal/worker-membership
WORKER_API_TOKEN=ключ_интеграции
```

Перезапустите FluffyStaff. При включённом API доступ предоставляется только при ответе `true`. Таймаут, ошибка или некорректный ответ закрывают доступ. При пустых переменных действуют записи из PostgreSQL и `WORKER_IDS`.

Для проверки откройте `/menu` с аккаунта, который есть в списке, и с аккаунта, которого там нет. Затем исключите первый аккаунт из списка и нажмите ранее выданную кнопку. FluffyStaff должен закрыть панель и обновить клавиатуру.

При передаче проекта приложите `.env.example`. Заполните рабочий `.env` на стороне владельца запуска.
