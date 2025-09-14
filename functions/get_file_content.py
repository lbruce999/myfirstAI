import os
from .config import MAX_CHARS
from google.genai import types


def get_file_content(working_directory, file_path):
    """Read a file within a constrained working directory.

    Always returns a string. On error, returns a string beginning with "Error:".
    Truncates long content to MAX_CHARS and appends a notice.
    """
    try:
        wd_abs = os.path.abspath(working_directory)
        target_abs = os.path.abspath(os.path.join(working_directory, file_path))

        # Guardrail: ensure target is inside working directory
        try:
            inside = os.path.commonpath([wd_abs, target_abs]) == wd_abs
        except ValueError:
            inside = False
        if not inside:
            return (
                f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
            )

        if not os.path.isfile(target_abs):
            return f'Error: File not found or is not a regular file: "{file_path}"'

        with open(target_abs, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()

        if len(content) > MAX_CHARS:
            notice = f' [...File "{file_path}" truncated at {MAX_CHARS} characters]'
            return content[:MAX_CHARS] + notice

        return content

    except Exception as e:
        return f"Error: {e}"


# Function declaration schema for LLM tool use
schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description=(
        "Reads the contents of a file relative to the working directory, "
        "with length limits for safety."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description=(
                    "The path to the file to read, relative to the working directory."
                ),
            ),
        },
    ),
)
