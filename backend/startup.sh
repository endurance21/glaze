#!/bin/bash
# Azure Web App startup script for Python FastAPI application
# Works with Oryx build system (uses antenv virtual environment)

# Azure automatically sets PORT environment variable
# Azure extracts files to /home/site/wwwroot
# Our structure: /home/site/wwwroot/backend/ contains the app code

# Change to backend directory where app code is located
cd /home/site/wwwroot/backend 2>/dev/null || cd backend 2>/dev/null || cd .

# Oryx creates a virtual environment - find it dynamically
# Oryx typically puts it in /tmp/<random>/antenv or in the current directory
echo "🔍 Searching for Python virtual environment..."

# Try to find antenv in common locations
ANTENV_PATH=""
if [ -d "/tmp" ]; then
    # Look for antenv in /tmp subdirectories (Oryx pattern)
    for tmp_dir in /tmp/*/antenv; do
        if [ -d "$tmp_dir" ] && [ -f "$tmp_dir/bin/python" ]; then
            ANTENV_PATH="$tmp_dir"
            break
        fi
    done
fi

# Check current directory and common locations
if [ -z "$ANTENV_PATH" ]; then
    if [ -d "antenv" ] && [ -f "antenv/bin/python" ]; then
        ANTENV_PATH="antenv"
    elif [ -d ".venv" ] && [ -f ".venv/bin/python" ]; then
        ANTENV_PATH=".venv"
    elif [ -d "venv" ] && [ -f "venv/bin/python" ]; then
        ANTENV_PATH="venv"
    fi
fi

if [ -n "$ANTENV_PATH" ]; then
    echo "✅ Found virtual environment: $ANTENV_PATH"
    PYTHON_CMD="$ANTENV_PATH/bin/python"
    PIP_CMD="$ANTENV_PATH/bin/pip"
else
    echo "⚠️  No virtual environment found, using system python"
    PYTHON_CMD="python"
    PIP_CMD="pip"
fi

echo "📌 Using Python: $PYTHON_CMD"
echo "📌 Using pip: $PIP_CMD"

# CRITICAL: Always ensure requirements.txt packages are installed BEFORE starting app
# Oryx might miss some packages, so we reinstall everything to be safe
echo "🔍 Ensuring all packages from requirements.txt are installed..."
if [ -f "requirements.txt" ]; then
    echo "📦 Installing/updating ALL packages from requirements.txt..."
    $PIP_CMD install --upgrade -r requirements.txt --no-cache-dir || {
        echo "❌ ERROR: Failed to install packages from requirements.txt"
        exit 1
    }
    echo "✅ Package installation complete"
else
    echo "⚠️  requirements.txt not found, installing critical packages..."
    $PIP_CMD install --no-cache-dir \
        langchain-ollama==0.1.3 \
        langchain-openai>=1.0.0 \
        langchain-huggingface>=0.0.3 \
        langchain-tavily>=0.2.15 || {
        echo "❌ ERROR: Failed to install critical packages"
        exit 1
    }
fi

# Verify critical packages BEFORE starting app - fail if missing
echo "🔍 Verifying critical packages are importable..."
VERIFICATION_FAILED=0

if ! $PYTHON_CMD -c "import langchain_ollama" 2>&1; then
    echo "❌ ERROR: langchain-ollama cannot be imported!"
    VERIFICATION_FAILED=1
fi

if ! $PYTHON_CMD -c "import langchain_openai" 2>&1; then
    echo "❌ ERROR: langchain-openai cannot be imported!"
    VERIFICATION_FAILED=1
fi

if [ $VERIFICATION_FAILED -eq 1 ]; then
    echo "⚠️  Some packages missing, attempting force reinstall..."
    $PIP_CMD install --no-cache-dir --force-reinstall \
        langchain-ollama==0.1.3 \
        langchain-openai>=1.0.0 \
        langchain-huggingface>=0.0.3 || {
        echo "❌ FATAL: Cannot install critical packages. Exiting."
        exit 1
    }
    
    # Verify again - this time fail if still missing
    echo "🔍 Re-verifying packages..."
    if ! $PYTHON_CMD -c "import langchain_ollama" 2>&1; then
        echo "❌ FATAL: langchain-ollama still cannot be imported!"
        echo "   Python path: $($PYTHON_CMD -c 'import sys; print(\"\\n\".join(sys.path))')"
        echo "   Installed packages: $($PIP_CMD list | grep langchain)"
        exit 1
    fi
    echo "✅ Packages verified after reinstall"
else
    echo "✅ All critical packages verified"
fi

# Start the application
echo "🚀 Starting application with $PYTHON_CMD..."
$PYTHON_CMD -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}

