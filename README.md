---
title: nethras_portfolio_chat
app_file: app.py
sdk: gradio
sdk_version: 5.49.1
---
# Portfolio Chat Application

An interactive chat application that answers questions about professional background using AI. The application uses Google's Gemini API via OpenAI-compatible interface and provides a Gradio-based chat interface.

## Overview

This project consists of two main components:

1. **`profile_summarizer.ipynb`** - A Jupyter notebook that generates a comprehensive summary from resume, LinkedIn profile, and projects
2. **`app.py`** - The main chat application that uses the generated summary to answer questions

## Project Structure

```
my_portfolio_chat/
├── app.py                      # Main chat application
├── profile_summarizer.ipynb   # Notebook to generate summary
├── resources/                  # Source documents and generated summary
│   ├── Nethra_BangaloreVijayadas.pdf  # Resume PDF
│   ├── Profile.pdf                    # LinkedIn profile PDF
│   ├── projects.txt                  # Projects description
│   └── summary.txt                   # Generated summary (created by notebook)
├── .env                        # Environment variables (GOOGLE_API_KEY)
└── README.md                   # This file
```
Note: resources folder is empty in github. Add the folder and add your resume/ linkedin profile
## Prerequisites

- Python 3.12 or higher
- [uv](https://github.com/astral-sh/uv) package manager
- Google Gemini API key

## Setup

### 1. Install Dependencies

Install all project dependencies using `uv`:

```bash
uv sync
```

This will create a virtual environment and install all required packages listed in `pyproject.toml`.

### 2. Configure Environment Variables

Create a `.env` file in the project root with your Google Gemini API key:

```bash
GOOGLE_API_KEY=your_api_key_here
```

Get your API key from [Google AI Studio](https://makersuite.google.com/app/apikey).

### 3. Prepare Resources

Ensure the following files are present in the `resources/` directory:

- `Nethra_BangaloreVijayadas.pdf` - Resume PDF
- `Profile.pdf` - LinkedIn profile PDF  
- `projects.txt` - Text file containing project descriptions

## Usage

### Step 1: Generate Summary

First, run the `profile_summarizer.ipynb` notebook to generate the summary:

1. Open the notebook in Jupyter:
   ```bash
   uv run jupyter notebook profile_summarizer.ipynb
   ```

2. Run all cells in the notebook. This will:
   - Parse the PDF and text files
   - Generate a comprehensive summary using Gemini API
   - Save the summary to `resources/summary.txt`

Alternatively, you can run it programmatically:
```bash
uv run jupyter nbconvert --to notebook --execute profile_summarizer.ipynb
```

### Step 2: Run the Chat Application

Once the summary is generated, start the chat application:

```bash
uv run app.py
```

This will:
- Load the summary from `resources/summary.txt`
- Start a Gradio web interface
- Display a URL (typically `http://127.0.0.1:7860`)

Open the URL in your browser to start chatting!

## How It Works

### Profile Summarizer (`profile_summarizer.ipynb`)

1. **Parse Files**: Extracts text from PDF files (resume, LinkedIn profile) and reads text files (projects)
2. **Generate Summary**: Uses Gemini API to create a comprehensive summary that merges all information
3. **Save Summary**: Writes the summary to `resources/summary.txt` for use by the chat app

### Chat Application (`app.py`)

1. **Load Summary**: Reads the generated summary from `resources/summary.txt`
2. **Process Questions**: For each user question:
   - First API call: LLM calls a tool to record the question (either `handle_known_question` or `handle_unknown_questions`)
   - Second API call: LLM provides the final answer based on the summary
3. **Tool Tracking**: 
   - Questions that can be answered are recorded via `handle_known_question` tool
   - Questions outside scope are recorded via `handle_unknown_questions` tool
4. **Return Response**: Provides the answer to the user via Gradio interface

## Features

- **Interactive Chat Interface**: Clean, user-friendly Gradio-based chat UI
- **Intelligent Question Handling**: Automatically determines if questions can be answered
- **Question Tracking**: Records all questions (answered and unanswered) via ntfy.sh notifications
- **Tool-Based Architecture**: Uses LLM function calling for reliable question classification

## Troubleshooting

### Error: "Missing required argument: summary.txt"

Make sure you've run `profile_summarizer.ipynb` first to generate `resources/summary.txt`.

### Error: "GOOGLE_API_KEY not found"

Ensure your `.env` file exists in the project root and contains `GOOGLE_API_KEY=your_key`.

### Error: "finish_reason is stop, expected 'tool_calls'"

The LLM should always call a tool first. If this error occurs, check:
- The system prompt is correctly loaded
- The summary file exists and is readable
- The API key is valid

## Dependencies

- `openai` - OpenAI SDK (used for Gemini API)
- `gradio` - Web interface framework
- `pypdf` - PDF text extraction
- `python-dotenv` - Environment variable management
- `requests` - HTTP requests for notifications
- `ipykernel` - Jupyter notebook support

## Author

Nethra Vijayadas

## License

This project is for personal/portfolio use.

