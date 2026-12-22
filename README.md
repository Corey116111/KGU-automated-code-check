# Локальный запуск 

```powershell
docker compose up -d --build
```

Compose запускает сервис заданий, сервис отправок, Judge0.


В другом терминале из корня репозитория необходимо запустить фронтенд:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend: http://localhost:5173
Docs: http://localhost:8000/docs


