"""
Command-line LLM assistant that can call the local file-system tools.

Run: python llm_file_assistant.py
Set OPENAI_API_KEY in .env before starting.
"""
from __future__ import annotations

import json
import os
from dotenv import load_dotenv
from openai import OpenAI

import fs_tools

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4")
client = OpenAI()

TOOLS = [
    {
        "type": "function",
        "name": "read_file",
        "description": "Read a PDF, DOCX, or TXT resume and return its extracted text and metadata.",
        "parameters": {
            "type": "object",
            "properties": {"filepath": {"type": "string", "description": "Path relative to the workspace, e.g. resumes/john_doe.pdf"}},
            "required": ["filepath"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "list_files",
        "description": "List files in a workspace directory. Optionally filter by extension such as .pdf or .docx.",
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {"type": "string"},
                "extension": {"type": ["string", "null"]},
            },
            "required": ["directory", "extension"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "write_file",
        "description": "Write text content to a file inside the workspace, creating parent directories if needed.",
        "parameters": {
            "type": "object",
            "properties": {"filepath": {"type": "string"}, "content": {"type": "string"}},
            "required": ["filepath", "content"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "search_in_file",
        "description": "Search a PDF, DOCX, or TXT file for a case-insensitive keyword and return matching context.",
        "parameters": {
            "type": "object",
            "properties": {"filepath": {"type": "string"}, "keyword": {"type": "string"}},
            "required": ["filepath", "keyword"],
            "additionalProperties": False,
        },
    },
]

TOOL_FUNCTIONS = {
    "read_file": fs_tools.read_file,
    "list_files": fs_tools.list_files,
    "write_file": fs_tools.write_file,
    "search_in_file": fs_tools.search_in_file,
}

INSTRUCTIONS = """
You are a helpful resume-file assistant.
Use the provided file tools whenever the user asks to inspect, list, search, or create files.
The workspace contains a resumes/ directory and an output/ directory.
For requests to read all resumes, first list_files("resumes", null), then read each supported file.
For finding resumes mentioning a skill, list the resumes and use search_in_file on each candidate file.
For a summary file, read the requested resume, write a concise factual summary, then use write_file
to save it under output/. Do not claim a file was read, searched, or written unless a tool result confirms it.
Use paths relative to the workspace. Never attempt to access files outside the workspace.
"""

def ask_assistant(user_message: str) -> str:
    """Send a user request, execute any requested tools, and return the final answer."""
    conversation_input = [{"role": "user", "content": user_message}]
    response = client.responses.create(
        model=MODEL,
        instructions=INSTRUCTIONS,
        tools=TOOLS,
        input=conversation_input,
        tool_choice="auto",
    )

    # A response may contain several tool calls; continue until the model returns text.
    for _ in range(8):
        calls = [item for item in response.output if getattr(item, "type", None) == "function_call"]
        if not calls:
            return response.output_text or "I couldn't generate a response."

        conversation_input.extend(response.output)
        for call in calls:
            try:
                arguments = json.loads(call.arguments)
                function = TOOL_FUNCTIONS.get(call.name)
                if function is None:
                    result = {"success": False, "error": f"Unknown tool: {call.name}"}
                else:
                    result = function(**arguments)
            except Exception as exc:
                result = {"success": False, "error": f"{type(exc).__name__}: {exc}"}

            conversation_input.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(result, ensure_ascii=False),
            })

        response = client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            tools=TOOLS,
            input=conversation_input,
            tool_choice="auto",
        )

    return "Stopped after 8 tool-calling rounds to prevent an endless loop."


def main() -> None:
    print("LLM Resume File Assistant")
    print("Type 'exit' to quit.\n")
    while True:
        try:
            user_message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if user_message.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        if not user_message:
            continue
        try:
            print(f"\nAssistant: {ask_assistant(user_message)}\n")
        except Exception as exc:
            print(f"\nError: {type(exc).__name__}: {exc}")
            print("Check your API key, model name, and internet connection.\n")


if __name__ == "__main__":
    main()
