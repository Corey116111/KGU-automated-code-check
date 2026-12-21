# Локальный запуск CodeJudge

Запусти Docker Desktop в режиме Linux-контейнеров. Из корня репозитория запусти весь бэкенд:

```powershell
docker compose up -d --build
```

Compose запускает сервис заданий, сервис отправок, Judge0 с worker и их базы. Первый запуск скачает образы, включая ранее использованную сборку Judge0 для Docker Desktop с cgroup v2.

Если сервисы уже запущены через старые Compose-файлы, сначала останови их через `docker compose -f <старый-файл> stop`. Это освобождает порты и тома. Новый Compose использует прежние тома заданий и отправок со стандартными именами `task-service_pgdata` и `submission-service_submission_pgdata`. Для очереди Judge0 создаётся отдельная база.

В другом терминале из корня репозитория запусти фронтенд:

```powershell
cd frontend
npm ci
npm run dev
```

Открой [фронтенд](http://localhost:5173). API заданий доступен на [порту 8000](http://localhost:8000/docs), API отправок и реальной проверки через Judge0 — на [порту 8001](http://localhost:8001/docs).

В текущей версии страницы задачи кнопка отправки использует демонстрационный результат. Для реальной проверки через Swagger отправь `POST /api/submissions` с полями `task_id`, `language_code` (например, `python`) и `source_code`. Затем открой `GET /api/submissions/{submission_id}` с полученным ID. У выбранной задачи должны быть тест-кейсы.

Из корня репозитория можно посмотреть статус через `docker compose ps`, логи проверки через `docker compose logs -f submission-service judge0-worker` и остановить бэкенд через `docker compose stop`.
