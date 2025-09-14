import os
from google.genai import types


def get_files_info(working_directory, directory="."):
    """List directory contents within a constrained working directory.

    Always returns a string. On error, returns a string beginning with "Error:".
    """
    try:
        wd_abs = os.path.abspath(working_directory)
        target_abs = os.path.abspath(os.path.join(working_directory, directory))

        # Guardrail: ensure target is inside working directory
        try:
            inside = os.path.commonpath([wd_abs, target_abs]) == wd_abs
        except ValueError:
            # Different drives on Windows or other path issues
            inside = False
        if not inside:
            return (
                f"Error: Cannot list \"{directory}\" as it is outside the permitted working directory"
            )

        if not os.path.isdir(target_abs):
            return f"Error: \"{directory}\" is not a directory"

        lines = []
        for name in os.listdir(target_abs):
            path = os.path.join(target_abs, name)
            try:
                is_dir = os.path.isdir(path)
                size = os.path.getsize(path)
                lines.append(f"- {name}: file_size={size} bytes, is_dir={is_dir}")
            except Exception as e:  # Catch per-entry errors and continue
                lines.append(f"- {name}: Error: {e}")

        return "\n".join(lines)

    except Exception as e:
        return f"Error: {e}"


# Function declaration schema for LLM tool use
schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description=(
        "Lists files in the specified directory along with their sizes, "
        "constrained to the working directory."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description=(
                    "The directory to list files from, relative to the working "
                    "directory. If not provided, lists files in the working directory itself."
                ),
            ),
        },
    ),
)
