# Auto-loop

An autonomous AI research loop that searches the web, synthesizes cited reports in Vietnamese, and iteratively evaluates them against quality criteria before saving the final output.

## How It Works

1. **Search (`web_search`)**: Queries the web using the Tavily API (`search_depth="advanced"`, up to 5 results per query).
2. **Synthesize (`synthesize_report`)**: Uses Gemini (`gemini-4-hydrogen`) to draft a concise Vietnamese report with inline source URLs based only on the collected search results.
3. **Evaluate (`evaluate_report`)**: Uses Gemini in JSON mode to grade the draft against `CRITERIA.md`.
   - If `passed` is `true`, the report is saved to `reports/report_YYYY-MM-DD_HH-MM.md`.
   - If `passed` is `false`, the loop waits 15 seconds and runs another search using `next_query` (up to `MAX_RETRIES = 3` attempts).

## Project Structure

- `research_loop.py` — Main research, synthesis, evaluation, and reporting loop.
- `CRITERIA.md` — Evaluation rubric used by the judge step.
- `requirements.txt` — Python dependencies.
- `reports/` — Generated Markdown reports.
- `.github/workflows/daily-research.yml` — GitHub Actions workflow for scheduled daily runs and manual `workflow_dispatch` triggers.

## Setup

### 1. Install dependencies

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root with your API keys:

```env
GEMINI_API_KEY=your_gemini_api_key
TAVILY_API_KEY=your_tavily_api_key
```

## Usage

Run with the default topic (`"Xu hướng công nghệ AI Agent mới nhất"`):

```bash
python research_loop.py
```

Or pass a custom topic as arguments:

```bash
python research_loop.py "Your research topic here"
```

## GitHub Actions Automation

The workflow in `.github/workflows/daily-research.yml` runs:
- **Daily** at `00:00 UTC` (`cron: '0 0 * * *'`)
- **Manually** via `workflow_dispatch` with an optional `topic` input

To enable it, add `GEMINI_API_KEY` and `TAVILY_API_KEY` to your repository's **Settings > Secrets and variables > Actions**. Generated reports are automatically committed and pushed to `reports/`.
