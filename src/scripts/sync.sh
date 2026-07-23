#!/bin/bash

set -euo pipefail

# --- Configuration ---
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
REPO_ROOT="$(dirname "$(dirname "$SCRIPT_DIR")")"

# --- Parse Arguments ---
DASHBOARD=false

for arg in "$@"; do
    case "$arg" in
        --dashboard) DASHBOARD=true ;;
        --help|-h)
            echo "Usage: sync.sh [OPTIONS]"
            echo ""
            echo "First-time setup for Skillwaggle platform."
            echo "For skill management, use the 'skillwaggle' CLI."
            echo ""
            echo "Options:"
            echo "  --dashboard   Launch Skillwaggle web dashboard"
            echo "  --help, -h    Show this help message"
            echo ""
            echo "Skill management:"
            echo "  skillwaggle list              List available skills"
            echo "  skillwaggle install <name>    Install a skill"
            echo "  skillwaggle uninstall <name>  Uninstall a skill"
            echo "  skillwaggle sync              Git pull + refresh skills"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg"
            exit 1
            ;;
    esac
done

# --- Dashboard Logic ---
if [ "$DASHBOARD" = true ]; then
    echo "Launching Skillwaggle Dashboard..."
    if [ ! -d "$REPO_ROOT/.venv" ]; then
        echo "Error: Virtual environment not found. Please run 'python3 -m venv .venv' and install dependencies."
        exit 1
    fi
    source "$REPO_ROOT/.venv/bin/activate"
    python3 "$REPO_ROOT/src/skillwaggle/api/main.py"
    exit 0
fi

# --- Health Checks ---
echo "Checking environment..."

if ! command -v git &> /dev/null; then
    echo "Error: git is not installed."
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed."
    exit 1
fi

echo "Environment OK."

# --- Path Registration ---
echo "$REPO_ROOT" > "$HOME/.skillwaggle_root"
echo "Registered platform root at: $REPO_ROOT"

# --- Install Global Dependencies ---
echo ""
echo "Installing global dependencies..."
if [ -f "$REPO_ROOT/requirements.txt" ]; then
    pip3 install -q -r "$REPO_ROOT/requirements.txt" 2>&1 | sed 's/^/   /'
fi
pip3 install -q -e "$REPO_ROOT" 2>&1 | sed 's/^/   /'
echo "Dependencies installed."

# --- Write Sync State ---
current_commit=$(git -C "$REPO_ROOT" rev-parse HEAD 2>/dev/null || echo "unknown")

cat > "$HOME/.skillwaggle_sync_state" <<EOF
commit=$current_commit
timestamp=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
repo_root=$REPO_ROOT
EOF

echo ""
echo "Setup complete! (commit: ${current_commit:0:8})"
echo ""
echo "Next steps:"
echo "  skillwaggle list              Browse available skills"
echo "  skillwaggle install <name>    Install a skill"
echo "  skillwaggle status            Check installation status"
echo "  skillwaggle dashboard         Open the web dashboard"
