# Локальный запуск

```powershell
docker compose up -d --build --wait --wait-timeout 300 --remove-orphans
```

Compose запускает сервис заданий, сервис отправок, их базы и Piston.
При первом запуске Piston скачивает Python 3.12 и Mono 6.12 для C#.
Рантаймы сохраняются в томе Docker и используются при следующих запусках.
Для локального запуска нужен Docker с Linux-контейнерами и cgroup v2.

В новых заданиях доступны Python 3 и C#. Если старое задание разрешает
только другие языки, выберите поддерживаемый язык в редакторе задания.


В другом терминале из корня репозитория необходимо запустить фронтенд:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend: http://localhost:5173
Docs: http://localhost:8000/docs
