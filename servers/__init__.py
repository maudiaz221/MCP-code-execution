"""Tool registry for discovering and loading tool definitions."""
from pathlib import Path


def list_tools(server: str = None) -> str:
    """Generate file tree of available tools."""
    servers_dir = Path(__file__).parent
    tree_lines = []

    for server_dir in sorted(servers_dir.iterdir()):
        if server_dir.is_dir() and not server_dir.name.startswith('_'):
            if server and server != server_dir.name:
                continue
            tree_lines.append(f"{server_dir.name}/")
            for tool_file in sorted(server_dir.glob("*.py")):
                if not tool_file.name.startswith('_'):
                    tree_lines.append(f"  └── {tool_file.stem}")

    return "\n".join(tree_lines)


def read_tool(path: str) -> str:
    """Read tool file to see interface."""
    servers_dir = Path(__file__).parent
    tool_path = servers_dir / path
    if not tool_path.exists():
        if not path.endswith('.py'):
            tool_path = servers_dir / f"{path}.py"
    if not tool_path.exists():
        raise FileNotFoundError(f"Tool not found: {path}")
    return tool_path.read_text()
