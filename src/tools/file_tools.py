import os
from src.config import settings

BASE_FOLDER = settings.GENERATED_PROJECTS_FOLDER
os.makedirs(BASE_FOLDER, exist_ok=True)

def list_files() -> str:
    """List all files in the generated project folder"""
    files = os.listdir(BASE_FOLDER)
    return "\n".join(files) if files else "No files found."

def read_file(filename: str) -> str:
    """Read content of a file from the generated project folder"""
    path = os.path.join(BASE_FOLDER, filename)
    if not os.path.exists(path):
        return f"File {filename} does not exist."
    with open(path, "r") as f:
        return f.read()

def write_file(filename: str, content: str) -> str:
    """Write content to a file in the generated project folder"""
    try:
        path = os.path.join(BASE_FOLDER, filename)
        with open(path, "w") as f:
            f.write(content)
        return f"Successfully wrote to {filename}."
    except Exception as e:
        return f"Error writing file: {str(e)}"
