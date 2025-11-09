import os
from typing import List, Dict


def list_files(base_folder: str) -> str:
    """List all files in the user's project folder"""
    if not os.path.exists(base_folder):
        return "No files found."
    files = [f for f in os.listdir(base_folder) if os.path.isfile(os.path.join(base_folder, f))]
    return "\n".join(files) if files else "No files found."


def read_file(base_folder: str, filename: str) -> str:
    """Read content of a file from the user's project folder"""
    path = os.path.join(base_folder, filename)
    print(f"[FileTools] Reading from: {path}")  # DEBUG
    if not os.path.exists(path):
        return f"File {filename} does not exist."
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_file(base_folder: str, filename: str, content: str) -> str:
    """Write content to a file in the user's project folder"""
    try:
        path = os.path.join(base_folder, filename)
        print(f"[FileTools] Writing to: {path}")  # DEBUG
        print(f"[FileTools] base_folder={base_folder}, filename={filename}")  # DEBUG
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote to {filename}."
    except Exception as e:
        return f"Error writing file: {str(e)}"


def get_all_files_content(base_folder: str) -> Dict[str, str]:
    """Get content of all files in the project"""
    files_content = {}
    if os.path.exists(base_folder):
        for filename in os.listdir(base_folder):
            filepath = os.path.join(base_folder, filename)
            if os.path.isfile(filepath):
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        files_content[filename] = f.read()
                except Exception as e:
                    files_content[filename] = f"Error reading: {str(e)}"
    return files_content
