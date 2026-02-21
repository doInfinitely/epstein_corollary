# Epstein Corollary

A local web application for tracking and engaging with Jeffrey Epstein-related content across YouTube and Reddit.

## Features

- **Standalone Crawler**: CLI tool with stop/resume capability that outputs to JSON
- **LLM-Powered Relevance Detection**: Uses GPT-4o-mini to assess content relevance (with keyword fallback)
- **Account Linking**: Connect your YouTube and Reddit accounts via OAuth
- **Direct Replies**: Post comments on videos/posts or reply to comments directly from the dashboard
- **Source Tracking**: Each card shows the original platform and links to the source

## Architecture

```
├── crawler/           # Standalone CLI crawler
│   ├── crawler.py           # Main crawler script
│   └── data/
│       ├── content.json     # Crawled content (read by frontend)
│       └── progress.json    # Crawl progress (for resume)
├── backend/           # FastAPI Python backend
│   └── app/
│       ├── routes/          # API endpoints
│       └── services/        # YouTube, Reddit OAuth services
└── frontend/          # React + TypeScript frontend
    └── src/
        ├── components/      # React components
        └── api.ts           # API client
```

## Setup

### 1. Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key

### 2. API Keys Configuration

Create a `.env` file in the project root:

```bash
# Required for crawling
OPENAI_API_KEY=your-openai-key
YOUTUBE_API_KEY=your-youtube-api-key

# For posting (OAuth) - optional, needed only for reply functionality
YOUTUBE_CLIENT_ID=your-client-id
YOUTUBE_CLIENT_SECRET=your-secret
REDDIT_CLIENT_ID=your-reddit-id
REDDIT_CLIENT_SECRET=your-reddit-secret
```

### 3. Backend Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
cd backend
uvicorn app.main:app --reload --port 8000
```

The API will be available at http://localhost:8000

### 4. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The UI will be available at http://localhost:5173

## Crawler Usage

The crawler is a standalone CLI tool that can be stopped and resumed:

```bash
cd crawler

# Run a full crawl
python crawler.py

# Resume an interrupted crawl
python crawler.py --resume

# Crawl only YouTube
python crawler.py --platform youtube

# Crawl only Reddit  
python crawler.py --platform reddit

# Reset progress and start fresh
python crawler.py --reset
```

### Interrupt Handling

Press `Ctrl+C` at any time to gracefully stop the crawler. Progress is saved automatically, and you can resume later with `--resume`.

### Output

The crawler outputs to `crawler/data/content.json`:

```json
{
  "generated_at": "2024-01-15T10:30:00",
  "total_items": 150,
  "stats": {
    "youtube_videos": 45,
    "youtube_comments": 30,
    "reddit_posts": 50,
    "reddit_comments": 25
  },
  "items": [...]
}
```

## Web App Usage

1. **Run the Crawler**: First populate data using the CLI
2. **Open the App**: Go to http://localhost:5173
3. **Connect Accounts** (optional): Link YouTube/Reddit for reply functionality
4. **Browse Content**: View cards for videos, posts, and comments
5. **Filter**: Use the filter bar to narrow by platform or content type
6. **Reply**: Click "Reply" on any card to post a response

## Content Detection

The crawler uses a two-stage relevance system:

1. **Keyword Matching**: Quick pre-filter using terms like "Epstein", "Ghislaine Maxwell", etc.
2. **LLM Analysis**: GPT-4o-mini evaluates content relevance and provides a 0-100 score

Topics considered relevant:
- Jeffrey Epstein and his crimes
- Ghislaine Maxwell
- Legal documents and court cases
- Victims' testimonies
- Associated individuals and locations

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/content/` | GET | List all crawled content |
| `/api/content/stats` | GET | Content statistics |
| `/api/content/item/{id}` | GET | Get item by external ID |
| `/api/accounts/` | GET | Connected accounts |
| `/api/auth/youtube` | GET | Start YouTube OAuth |
| `/api/auth/reddit` | GET | Start Reddit OAuth |
| `/api/reply/` | POST | Post a reply to content |

## Security Notes

- OAuth tokens are stored in a local SQLite database
- Never commit your `.env` file or expose API keys
- This is intended for local use only

## License

MIT
