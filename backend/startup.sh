#!/bin/bash
# Azure Web App startup script for Python FastAPI application

# Start the application
# Azure automatically installs dependencies via Oryx build, so we just start the app
python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}

