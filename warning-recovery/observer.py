"""A separate local Gitea identity with read-only access to the fictional desk."""
import re
import subprocess

from tracker import Client, USER, require

READER = "sales-viewer"
REPO = f"/repos/{USER}/sales"


def create_reader(command, opts, port, _):
    result = subprocess.run(command + [
        "admin", "user", "create", "--username", READER, "--email", "reader@example.invalid",
        "--random-password", "--must-change-password=false", "--access-token",
        "--access-token-scopes", "read:repository,read:issue,read:user"],
        **opts, capture_output=True, check=True, timeout=35, text=True)
    match = re.search(r"(?i)access token[^\n]*?([0-9a-f]{40})\b", result.stdout)
    require(match, "No local viewer token")
    return Client(port, match.group(1))


def open_desk(owner, reader):
    repo = owner.request("POST", "/user/repos", {"name": "sales", "private": True}, 201)
    require(repo["private"] and repo["has_issues"], "Private issue tracker required")
    owner.request("PUT", REPO + "/collaborators/" + READER, {"permission": "read"}, 204)
    check_reader(reader)


def check_reader(reader):
    me = reader.request("GET", "/user")
    rights = reader.request("GET", REPO)["permissions"]
    require(me["login"] == READER and not me["is_admin"], "Wrong reader")
    require(rights["pull"] and not rights["push"] and not rights["admin"], "Unexpected access")
