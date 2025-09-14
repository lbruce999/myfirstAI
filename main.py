import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import get_files_info, schema_get_files_info
from functions.get_file_content import get_file_content, schema_get_file_content
from functions.run_python_file import run_python_file, schema_run_python_file
from functions.write_file import write_file, schema_write_file


def call_function(function_call_part: types.FunctionCall, verbose: bool = False) -> types.Content:
    function_name = function_call_part.name
    args = dict(function_call_part.args or {})

    if verbose:
        print(f"Calling function: {function_name}({args})")
    else:
        print(f" - Calling function: {function_name}")

    # Map function names to actual callables
    function_map = {
        "get_files_info": get_files_info,
        "get_file_content": get_file_content,
        "run_python_file": run_python_file,
        "write_file": write_file,
    }

    func = function_map.get(function_name)
    if not func:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"error": f"Unknown function: {function_name}"},
                )
            ],
        )

    # Inject working directory (LLM cannot set it)
    args["working_directory"] = "calculator"

    try:
        result = func(**args)
    except Exception as e:
        result = f"Error: {e}"

    return types.Content(
        role="tool",
        parts=[
            types.Part.from_function_response(
                name=function_name,
                response={"result": result},
            )
        ],
    )


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set in environment")

    args = sys.argv[1:]
    verbose = False
    if args and args[-1] == "--verbose":
        verbose = True
        args = args[:-1]

    if not args:
        print("Error: Missing prompt. Usage: python main.py \"your prompt here\" [--verbose]")
        raise SystemExit(1)

    prompt = " ".join(args)
    
    system_prompt = (
        """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""
    ).strip()

    client = genai.Client(api_key=api_key)

    messages = [types.Content(role="user", parts=[types.Part(text=prompt)])]

    available_functions = types.Tool(
        function_declarations=[
            schema_get_files_info,
            schema_get_file_content,
            schema_run_python_file,
            schema_write_file,
        ]
    )

    final_text = None
    for iteration in range(20):
        response = client.models.generate_content(
            model="gemini-2.0-flash-001",
            contents=messages,
            config=types.GenerateContentConfig(
                tools=[available_functions],
                system_instruction=system_prompt,
            ),
        )

        # Verbose usage per iteration
        if verbose:
            usage = getattr(response, "usage_metadata", None)
            p_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
            r_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
            print(f"Prompt tokens: {p_tokens}")
            print(f"Response tokens: {r_tokens}")

        # Append model candidates' content into the conversation
        for cand in getattr(response, "candidates", []) or []:
            if getattr(cand, "content", None):
                messages.append(cand.content)

        # If model produced final text, finish
        if getattr(response, "text", None):
            final_text = response.text
            break

        # Execute any function calls and append tool results as user message
        for part in getattr(response, "function_calls", []) or []:
            fc_result = call_function(part, verbose=verbose)
            fr = getattr(fc_result.parts[0], "function_response", None)
            if not fr or getattr(fr, "response", None) is None:
                raise RuntimeError("Tool call returned no function_response.response")
            if verbose:
                print(f"-> {fr.response}")
            # Convert function response into a user message for the next turn
            messages.append(
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_function_response(
                            name=getattr(fr, "name", part.name),
                            response=getattr(fr, "response", {}),
                        )
                    ],
                )
            )

    if final_text is not None:
        print(final_text)

    usage = getattr(response, "usage_metadata", None)
    prompt_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
    response_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0

    if verbose:
        print(f"User prompt: {prompt}")
        print(f"Prompt tokens: {prompt_tokens}")
        print(f"Response tokens: {response_tokens}")


if __name__ == "__main__":
    main()
