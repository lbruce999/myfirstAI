import os
from google.genai import types

def write_file(working_directory, file_path, content):
    """
    Write content to a file within a constrained working directory.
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
            return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'

        # Ensure the target directory exists
        target_dir = os.path.dirname(target_abs)
        os.makedirs(target_dir, exist_ok=True)

        # Write content to the file
        with open(target_abs, 'w', encoding='utf-8') as f:
            f.write(content)

        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'

    except Exception as e:
        return f"Error: {str(e)}"
        

# Function declaration schema for LLM tool use
schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description=(
        "Writes or overwrites a file with provided content, constrained to the working directory."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="Path to the file to write (relative).",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The text content to write to the file.",
            ),
        },
    ),
)
