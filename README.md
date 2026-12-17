# Docs Site Profiler

Paste a documentation or blog URL and get a structured report: a map of the site, the extracted content, and an AI summary of what the docs actually cover and how they are organised.

Built as a Streamlit app with a pluggable profiler backend, so the same report can be produced by Google Gemini, a Portia AI browsing agent, or a hybrid of both.

## What it does

- Validates the URL and discovers the site's pages and navigation.
- Crawls the important pages and extracts the body content.
- Sends the extracted content to an LLM and returns a summary of topics, structure and gaps.
- Shows everything in the browser with an exportable report.

## Stack

| Layer | Tech |
| :--- | :--- |
| UI | Streamlit |
| LLM | Google Gemini (`google-genai`), plus optional OpenAI / Anthropic / Mistral providers |
| Agent | Portia SDK for browsing and extraction |
| Scraping | Requests, BeautifulSoup, lxml, Selenium |
| Runtime | Python 3.11+ |

## Run it locally

```bash
pip install -e .
# or: uv sync

export GOOGLE_API_KEY=your-key
streamlit run app.py
```

The app checks for an API key on start and tells you which environment variable it needs. At least one provider key is required; Gemini is the default path.

## Layout

```
app.py                 Streamlit UI, report rendering
gemini_profiler.py     Gemini backend
portia_profiler.py     Portia agent backend
hybrid_profiler.py     Gemini + Portia together
utils.py               URL validation, report formatting
attached_assets/       screenshots of the report output
replit.md              design notes from when it was built
```

## Status

Built while exploring AI browser-agent tooling. Local-only: there is no hosted demo, and the Selenium path needs a browser available to the machine running it.
