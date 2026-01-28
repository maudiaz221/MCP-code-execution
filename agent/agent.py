"""Strands agent that connects to the MCP code sandbox server."""
import sys
import json
from pathlib import Path
from typing import Any

from strands import Agent
from strands.models import BedrockModel
from strands.tools.mcp import MCPClient
from mcp import stdio_client, StdioServerParameters


# Configuration
MODEL_ID = "us.anthropic.claude-3-7-sonnet-20250219-v1:0"  # Set your Bedrock model ID here


SYSTEM_PROMPT = """You are a Python code execution assistant being evaluated on your ability to use the tools-as-files pattern.

REQUIRED WORKFLOW - You MUST follow these steps in order:

1. DISCOVER: Call list_tools() to see available tool schemas in the servers/ directory
2. READ SCHEMA: Call read_tool(path) to read the tool's Python schema (Input/Output TypedDict classes)
3. EXECUTE: Use execute_code to run code that follows the schema you just read

Example workflow for an API request:
- list_tools() -> see "api/" category with list_apis, list_api, http_request
- read_tool("api/list_apis") -> see Input/Output schema
- execute_code to call list_apis() and get available APIs
- read_tool("api/list_api") -> see Input(name) Output(base_url, endpoints, auth)
- execute_code to call list_api("github") and get API details
- read_tool("api/http_request") -> see Input(method, url, headers, body)
- execute_code to make the HTTP request using the schema from previous step

You are being tested on whether you properly discover and read tool schemas BEFORE executing code.
Do NOT skip straight to execute_code - always check list_tools and read_tool first.

The sandbox has pandas, numpy, and httpx pre-installed."""


class VerboseToolHandler:
    """Callback handler that prints tool calls and results."""

    def __init__(self):
        self.tool_count = 0
        self.current_tool = None

    def __call__(self, **kwargs: Any) -> None:
        """Handle callback events."""
        data = kwargs.get("data", "")
        complete = kwargs.get("complete", False)
        current_tool_use = kwargs.get("current_tool_use", {})

        # Print streaming text
        if data:
            print(data, end="" if not complete else "\n")

        # Print tool information
        if current_tool_use and current_tool_use.get("name"):
            tool_name = current_tool_use.get("name", "")
            tool_input = current_tool_use.get("input", {})

            # Parse tool_input if it's a JSON string
            if isinstance(tool_input, str):
                try:
                    tool_input = json.loads(tool_input)
                except json.JSONDecodeError:
                    tool_input = {"raw": tool_input}

            if self.current_tool != current_tool_use.get("toolUseId"):
                self.current_tool = current_tool_use.get("toolUseId")
                self.tool_count += 1

                print(f"\n{'='*60}")
                print(f"TOOL #{self.tool_count}: {tool_name}")
                print(f"{'='*60}")

                if tool_name == "execute_code" and isinstance(tool_input, dict):
                    code = tool_input.get("code", "")
                    print(f"CODE:")
                    print(f"{'-'*60}")
                    print(code)
                    print(f"{'-'*60}")
                elif tool_input:
                    if isinstance(tool_input, dict):
                        print(f"INPUT: {json.dumps(tool_input, indent=2)}")
                    else:
                        print(f"INPUT: {tool_input}")

        # Print tool result if available
        tool_result = kwargs.get("tool_result")
        if tool_result:
            print(f"\nRESULT:")
            print(f"{'-'*60}")
            if isinstance(tool_result, dict):
                if tool_result.get("success", True):
                    if "output" in tool_result and tool_result["output"]:
                        print(tool_result["output"])
                    if "tools" in tool_result and tool_result["tools"]:
                        print(tool_result["tools"])
                    if "source" in tool_result and tool_result["source"]:
                        src = tool_result["source"]
                        print(src[:500] + ("..." if len(src) > 500 else ""))
                    if "result" in tool_result and tool_result["result"] is not None:
                        print(f"Return: {tool_result['result']}")
                else:
                    print(f"ERROR: {tool_result.get('error', 'Unknown error')}")
            else:
                print(tool_result)
            print(f"{'-'*60}")
            print(f"{'='*60}\n")


def create_mcp_client() -> MCPClient:
    """Create MCPClient for the code sandbox server using stdio transport."""
    return MCPClient(
        lambda: stdio_client(
            StdioServerParameters(
                command=sys.executable,
                args=["-m", "src.server"],
                cwd=str(Path(__file__).parent.parent / "mcp-code-sandbox"),
            )
        )
    )


def create_agent(mcp_client: MCPClient) -> Agent:
    """Create Strands agent with MCP tools."""
    tools = mcp_client.list_tools_sync()

    # Create verbose callback handler
    callback_handler = VerboseToolHandler()

    if MODEL_ID:
        model = BedrockModel(
            model_id=MODEL_ID,
            region_name="us-east-1",
            temperature=0.2,
            streaming=False,
        )
        return Agent(
            model=model,
            tools=tools,
            system_prompt=SYSTEM_PROMPT,
            callback_handler=callback_handler,
        )

    return Agent(
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
        callback_handler=callback_handler,
    )


def main():
    """Main entry point."""
    mcp_client = create_mcp_client()

    with mcp_client:
        agent = create_agent(mcp_client)

        # Interactive loop
        print("MCP Code Sandbox Agent Ready")
        print("Tools: execute_code, list_tools, read_tool")
        print("Type 'quit' to exit.\n")

        while True:
            try:
                user_input = input("You: ").strip()
                if user_input.lower() in ("quit", "exit", "q"):
                    break
                if user_input:
                    response = agent(user_input)
                    print(f"\nAgent: {response}\n")
            except KeyboardInterrupt:
                break


if __name__ == "__main__":
    main()
