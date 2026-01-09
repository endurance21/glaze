# Start/Stop Scripts

Scripts to easily start and stop the Glaze application (backend + frontend).

## Usage

**Start both services:**
```bash
./start.sh
```

**Stop both services:**
```bash
./stop.sh
```

## What the scripts do

### Start Script (`start.sh`)

1. ✅ Checks if services are already running
2. ✅ Creates virtual environment if needed (backend)
3. ✅ Installs dependencies if needed
4. ✅ Checks for `.env` file and creates from example if missing
5. ✅ Starts backend server on port 5001
6. ✅ Starts frontend server (Vite dev server)
7. ✅ Saves process IDs to `.pids` file
8. ✅ Shows service URLs and log locations

### Stop Script (`stop.sh`)

1. ✅ Reads process IDs from `.pids` file
2. ✅ Gracefully stops all processes
3. ✅ Force kills if needed
4. ✅ Cleans up port 5001 and 5000 if processes are stuck
5. ✅ Removes `.pids` file

## Logs

Logs are saved to:
- `logs/backend.log` - Backend server logs
- `logs/frontend.log` - Frontend server logs

## Troubleshooting

### Port already in use

If you get "port already in use" errors:
```bash
./stop.sh
# Wait a moment, then
./start.sh
```

### Processes not stopping

If processes don't stop:
```bash
# Manually kill by port
lsof -ti:5001 | xargs kill -9  # Backend
lsof -ti:5000 | xargs kill -9  # Frontend
```

### Permission denied

Make scripts executable:
```bash
chmod +x start.sh stop.sh
```

## Manual Start (Alternative)

If you prefer to start services manually:

**Backend:**
```bash
cd backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
python main.py
```

**Frontend:**
```bash
npm run dev
```

