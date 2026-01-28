#!/usr/bin/env python3
"""
In-container Python code executor.
Reads JSON input from stdin: {"code": "...", "timeout": 30}
Writes JSON output to stdout: {"success": bool, "output": str, "error": str, "result": any, "variables": dict}
"""
import sys
import json
import io
import traceback
from contextlib import redirect_stdout, redirect_stderr
from typing import Any


def serialize_result(obj: Any) -> Any:
    """Convert Python objects to JSON-serializable format."""
    if obj is None:
        return None
    if isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, (list, tuple)):
        return [serialize_result(item) for item in obj]
    if isinstance(obj, dict):
        return {str(k): serialize_result(v) for k, v in obj.items()}
    # Handle pandas DataFrames
    if hasattr(obj, 'to_dict'):
        try:
            return obj.to_dict(orient='records')
        except Exception:
            return str(obj)
    # Handle numpy arrays
    if hasattr(obj, 'tolist'):
        try:
            return obj.tolist()
        except Exception:
            return str(obj)
    # Handle numpy scalar types
    if hasattr(obj, 'item'):
        try:
            return obj.item()
        except Exception:
            pass
    return str(obj)


def execute_code(code: str) -> dict:
    """Execute Python code and return results."""
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()

    # Execution environment with common imports available
    exec_globals = {
        '__builtins__': __builtins__,
        '__name__': '__main__',
    }
    exec_locals = {}

    try:
        with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
            # Compile and execute the code
            compiled = compile(code, '<sandbox>', 'exec')
            exec(compiled, exec_globals, exec_locals)

        # Get the result variable if defined
        result = exec_locals.get('result', None)

        # Collect non-underscore variables
        variables = {}
        for k, v in exec_locals.items():
            if not k.startswith('_'):
                try:
                    variables[k] = serialize_result(v)
                except Exception:
                    variables[k] = f"<unserializable: {type(v).__name__}>"

        return {
            "success": True,
            "output": stdout_capture.getvalue(),
            "error": stderr_capture.getvalue(),
            "result": serialize_result(result),
            "variables": variables
        }
    except SyntaxError as e:
        return {
            "success": False,
            "output": stdout_capture.getvalue(),
            "error": f"SyntaxError: {e.msg} (line {e.lineno})\n{traceback.format_exc()}",
            "result": None,
            "variables": {}
        }
    except Exception as e:
        return {
            "success": False,
            "output": stdout_capture.getvalue(),
            "error": f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}",
            "result": None,
            "variables": {}
        }


def main():
    try:
        # Read JSON from stdin
        input_data = json.load(sys.stdin)
        code = input_data.get('code', '')

        # Execute code
        result = execute_code(code)

        # Output JSON result
        json.dump(result, sys.stdout)
        sys.stdout.flush()
    except json.JSONDecodeError as e:
        json.dump({
            "success": False,
            "output": "",
            "error": f"Invalid JSON input: {e}",
            "result": None,
            "variables": {}
        }, sys.stdout)
        sys.stdout.flush()
    except Exception as e:
        json.dump({
            "success": False,
            "output": "",
            "error": f"Executor error: {type(e).__name__}: {e}",
            "result": None,
            "variables": {}
        }, sys.stdout)
        sys.stdout.flush()


if __name__ == '__main__':
    main()
