import os
import subprocess
import sys

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse

import skillwaggle
from skillwaggle import config

app = FastAPI(title="Skillwaggle Dashboard")

# Templates and static assets live inside the installed package
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


def _unregistered_response():
    return JSONResponse(
        content={"error": "No hub registered. Run: skillwaggle init <git-url-or-path>"},
        status_code=503,
    )


@app.get("/")
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/skills")
async def get_skills():
    root = config.get_skillwaggle_root()
    if not root:
        return _unregistered_response()
    installed = config.get_installed_skills()
    skills = []
    for skill in config.discover_skills(root):
        skill_md = os.path.join(skill["path"], "SKILL.md")
        meta = config.parse_skill_frontmatter(skill_md)
        skills.append({
            "name": skill["name"],
            "description": skill["description"],
            "version": skill["version"],
            "author": skill["author"],
            "dependencies": meta.get("dependencies", {}),
            "runtimes": meta.get("runtimes", []),
            "path": f"hub/skills/{skill['dir_name']}",
            "installed": skill["dir_name"] in installed,
        })
    return JSONResponse(content=skills)


@app.post("/api/skills/{name}/install")
async def install_skill(name: str):
    root = config.get_skillwaggle_root()
    if not root:
        return _unregistered_response()
    skill_path = os.path.join(config.get_skills_dir(root), name)

    if not os.path.isdir(skill_path):
        return JSONResponse(content={"error": f"Skill '{name}' not found"}, status_code=404)

    # Symlink to each runtime directory
    for runtime_dir in config.runtime_dirs():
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

    installed = config.get_installed_skills()
    installed.add(name)
    config.save_installed_skills(installed)

    return JSONResponse(content={"status": "installed", "name": name})


@app.post("/api/skills/{name}/uninstall")
async def uninstall_skill(name: str):
    # Remove symlinks
    for runtime_dir in config.runtime_dirs():
        link_path = os.path.join(runtime_dir, name)
        if os.path.islink(link_path):
            os.remove(link_path)

    installed = config.get_installed_skills()
    installed.discard(name)
    config.save_installed_skills(installed)

    return JSONResponse(content={"status": "uninstalled", "name": name})


@app.get("/api/clients")
async def get_clients():
    root = config.get_skillwaggle_root()
    if not root:
        return _unregistered_response()
    clients_dir = os.path.join(config.get_hub_dir(root), "metadata", "clients")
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
    root = config.get_skillwaggle_root()
    return JSONResponse(content={
        "registered_root": root or "",
        "hub_exists": config.is_valid_hub_root(root) if root else False,
        "platform_version": skillwaggle.__version__,
    })


@app.get("/api/sync-status")
async def get_sync_status():
    if not os.path.exists(config.sync_state_file()):
        return JSONResponse(content={"synced": False})

    state = {}
    with open(config.sync_state_file(), "r") as f:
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
    uvicorn.run(app, host="127.0.0.1", port=8000)
