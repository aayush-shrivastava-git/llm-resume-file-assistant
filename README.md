# LLM Resume File Assistant

A small Python project demonstrating file-system tools and LLM function calling. The assistant can read PDF/DOCX/TXT resumes, list files, search for skills, and write summary files.

## Features

- `read_file(filepath)` — extracts text and metadata from PDF, DOCX, and TXT files.
- `list_files(directory, extension=None)` — lists files and their size/modified date.
- `write_file(filepath, content)` — writes UTF-8 text and creates parent directories.
- `search_in_file(filepath, keyword)` — case-insensitive search with surrounding context.
- OpenAI Responses API function calling — the model chooses tools, your Python code executes them, and the results are sent back to the model.

## Requirements

- Python 3.10+
- An OpenAI API key with API access and billing configured.

## Setup

### 1. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the API key

Copy `.env.example` to `.env` and add your key:

```env
OPENAI_API_KEY=your_real_api_key
OPENAI_MODEL=gpt-5.4
```

Never commit `.env` or share your API key. You can change `OPENAI_MODEL` to another model enabled for your API account that supports the Responses API and function calling.

### 4. Run the assistant

From the project root:

```bash
python llm_file_assistant.py
```

Try these prompts:

- `Read all resumes in the resumes folder. Give me a short summary of each.`
- `Find resumes mentioning Python experience.`
- `List only the PDF resumes.`
- `Read resumes/priya_resume.pdf and create a summary file for it. Save it as output/priya_summary.txt.`
- `Search jane_smith.docx for PostgreSQL.`

Type `exit` to quit.

## Test the file tools without an API key

You can test the core functions directly:

```bash
python -c "import fs_tools; print(fs_tools.list_files('resumes'))"
python -c "import fs_tools; print(fs_tools.search_in_file('resumes/john_doe.txt', 'python'))"
python -c "import fs_tools; print(fs_tools.read_file('resumes/priya_resume.pdf'))"
```

## How tool calling works

1. The application sends the user request and JSON-schema tool definitions to the model.
2. The model returns a function call with a tool name and JSON arguments.
3. Python maps the name to a local function and executes it.
4. The application sends the function result back using `function_call_output`.
5. The model produces a natural-language response. It can request additional tools in another round.

The LLM does not execute local Python code itself. Your application is responsible for executing each requested function and returning its result.

## Safety and implementation notes

- File paths are restricted to this project's workspace directory (`FS_WORKSPACE` can override the root).
- The assistant should only work with files placed in the workspace.
- PDF text extraction works for text-based PDFs. Scanned/image-only PDFs require OCR, which is outside this assignment's scope.
- The sample resumes are fictional and contain dummy contact details.
- The `output/` directory is ignored by Git except for `.gitkeep`.

## Demo video outline (2–3 minutes)

1. **0:00–0:20 — Introduction:** Show the project structure and explain that the LLM can call four Python tools.
2. **0:20–0:50 — List files:** Ask, `List all resumes in the resumes folder.` Point out the model-selected `list_files` tool.
3. **0:50–1:20 — Search:** Ask, `Find resumes mentioning Python experience.` Show `search_in_file` being called and the matching files/context.
4. **1:20–1:50 — Read:** Ask, `Read resumes/priya_resume.pdf and summarize it.` Show PDF text extraction.
5. **1:50–2:20 — Write:** Ask, `Create a summary file for resumes/priya_resume.pdf at output/priya_summary.txt.` Show the created file.
6. **2:20–2:40 — Wrap-up:** Briefly explain the tool-calling loop: model request → Python execution → tool result → final answer.

For a clearer demo, keep the terminal visible and narrate each tool call. Do not show your `.env` file or API key.
