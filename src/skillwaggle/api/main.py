import os
import subprocess
import sys

import yaml
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse

app = FastAPI(title="Skillwaggle Dashboard")

# Paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(BASE_DIR)))
HUB_DIR = os.path.join(REPO_ROOT, "hub")
SYNC_STATE_FILE = os.path.join(os.path.expanduser("~"), ".skillwaggle_sync_state")
INSTALLED_FILE = os.path.join(os.path.expanduser("~"), ".skillwaggle_installed")

RUNTIME_DIRS = [
    os.path.join(os.path.expanduser("~"), ".antigravity", "skills"),
    os.path.join(os.path.expanduser("~"), ".claude", "skills"),
]

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def parse_skill_frontmatter(skill_md_path):
    """Parse YAML frontmatter from a SKILL.md file."""
    if not os.path.exists(skill_md_path):
        return {}
    with open(skill_md_path, "r") as f:
        content = f.read()
    if not content.startswith("---"):
        return {}
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}
    try:
        return yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return {}


def get_installed_skills():
    """Read the set of installed skill names from ~/.skillwaggle_installed."""
    if not os.path.exists(INSTALLED_FILE):
        return set()
    with open(INSTALLED_FILE, "r") as f:
        return {line.strip() for line in f if line.strip()}


def save_installed_skills(installed):
    """Write the set of installed skill names to ~/.skillwaggle_installed."""
    with open(INSTALLED_FILE, "w") as f:
        for name in sorted(installed):
            f.write(name + "\n")


@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/skills")
async def get_skills():
    skills_dir = os.path.join(HUB_DIR, "skills")
    installed = get_installed_skills()
    skills = []
    if os.path.exists(skills_dir):
        for skill_name in sorted(os.listdir(skills_dir)):
            skill_path = os.path.join(skills_dir, skill_name)
            if os.path.isdir(skill_path):
                skill_md = os.path.join(skill_path, "SKILL.md")
                meta = parse_skill_frontmatter(skill_md)
                skills.append({
                    "name": meta.get("name", skill_name),
                    "description": meta.get("description", ""),
                    "version": meta.get("version", ""),
                    "author": meta.get("author", ""),
                    "dependencies": meta.get("dependencies", {}),
                    "runtimes": meta.get("runtimes", []),
                    "path": f"hub/skills/{skill_name}",
                    "installed": skill_name in installed,
                })
    return JSONResponse(content=skills)


@app.post("/api/skills/{name}/install")
async def install_skill(name: str):
    skills_dir = os.path.join(HUB_DIR, "skills")
    skill_path = os.path.join(skills_dir, name)

    if not os.path.isdir(skill_path):
        return JSONResponse(content={"error": f"Skill '{name}' not found"}, status_code=404)

    # Symlink to each runtime directory
    for runtime_dir in RUNTIME_DIRS:
        os.makedirs(runtime_dir, exist_ok=True)
        link_path = os.path.join(runtime_dir, name)
        if os.path.islink(link_path):
            os.remove(link_path)
        elif os.path.exists(link_path):
            continue
        os.symlink(skill_path, link_path)

    # Install per-skill dependencies
    req_file = os.path.join(skill_path, "requirements.txt")
    if os.path.exists(req_file):
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q", "-r", req_file],
            check=False,
        )

    installed = get_installed_skills()
    installed.add(name)
    save_installed_skills(installed)

    return JSONResponse(content={"status": "installed", "name": name})


@app.post("/api/skills/{name}/uninstall")
async def uninstall_skill(name: str):
    # Remove symlinks
    for runtime_dir in RUNTIME_DIRS:
        link_path = os.path.join(runtime_dir, name)
        if os.path.islink(link_path):
            os.remove(link_path)

    installed = get_installed_skills()
    installed.discard(name)
    save_installed_skills(installed)

    return JSONResponse(content={"status": "uninstalled", "name": name})


@app.get("/api/clients")
async def get_clients():
    clients_dir = os.path.join(HUB_DIR, "metadata", "clients")
    clients = []
    if os.path.exists(clients_dir):
        for client_file in os.listdir(clients_dir):
            if client_file.endswith(".md") and not client_file.startswith("_"):
                clients.append({
                    "id": client_file.replace(".md", ""),
                    "file": client_file
                })
    return JSONResponse(content=clients)


@app.get("/api/status")
async def get_status():
    skillwaggle_root_file = os.path.join(os.path.expanduser("~"), ".skillwaggle_root")
    registered_root = ""
    if os.path.exists(skillwaggle_root_file):
        with open(skillwaggle_root_file, "r") as f:
            registered_root = f.read().strip()

    return JSONResponse(content={
        "repo_root": REPO_ROOT,
        "registered_root": registered_root,
        "hub_exists": os.path.exists(HUB_DIR)
    })


@app.get("/api/sync-status")
async def get_sync_status():
    if not os.path.exists(SYNC_STATE_FILE):
        return JSONResponse(content={"synced": False})

    state = {}
    with open(SYNC_STATE_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if "=" in line:
                key, value = line.split("=", 1)
                state[key] = value

    return JSONResponse(content={
        "synced": True,
        "commit": state.get("commit", ""),
        "timestamp": state.get("timestamp", ""),
        "repo_root": state.get("repo_root", ""),
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
