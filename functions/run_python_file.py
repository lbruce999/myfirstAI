import os
import subprocess
from google.genai import types
def run_python_file(working_directory, file_path, args=[]):
    try:
        wd_abs = os.path.abspath(working_directory)
        target_abs = os.path.abspath(os.path.join(working_directory, file_path))

        # Guardrail: ensure target is inside working directory
        try:
            inside = os.path.commonpath([wd_abs, target_abs]) == wd_abs
        except ValueError:
            inside = False
        if not inside:
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        if not os.path.isfile(target_abs):
            return f'Error: File "{file_path}" not found.'
        if not target_abs.endswith('.py'):
            return f'Error: "{file_path}" is not a Python file.'
        
        completed_process = subprocess.run(
            ['python', target_abs] + args,
            capture_output=True,
            text=True,
            cwd=wd_abs
        )  # Use text=True to get string output instead of bytes
        stdout = completed_process.stdout.strip()
        stderr = completed_process.stderr.strip()
        exit_code = completed_process.returncode    
        output_parts = []
        if stdout:
            output_parts.append(f'STDOUT:\n{stdout}')
        if stderr:
            output_parts.append(f'STDERR:\n{stderr}')
        if exit_code != 0:
            output_parts.append(f'Process exited with code {exit_code}')
        if not output_parts:
            return 'No output produced.'
        return '\n'.join(output_parts)                      
    except Exception as e:
        return f"Error: executing Python file: {e}"
        # Execute the Python file with subprocess


# Function declaration schema for LLM tool use
schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description=(
        "Executes a Python file relative to the working directory and returns its output."
    ),
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="Path to the Python file to execute (relative).",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="Optional list of string arguments to pass to the script.",
            ),
        },
    ),
)
