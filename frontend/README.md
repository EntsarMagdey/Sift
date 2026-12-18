# Sift: the search interface

React interface for the Information Retrieval project. It shows the collection as a 3D archive in which every sheet is one article. A search lights up the matching sheets, and the best ones step forward as printed pages with the query words highlighted. The interface sends searches to the Python engine and shows what comes back. All matching and ranking happens in Python.

Built with React, Vite, JavaScript, Tailwind CSS, React Router, Axios, Framer Motion, Lucide and Three.js (for the archive).

## Run it

You need Node.js 22 or newer, and the Python server from `../backend`.

**1. Start the Python server** from the project folder:

```powershell
pip install -r backend/requirements.txt
python scripts/download_assets.py        # documents and index; skipped when already present
python -m uvicorn app.main:app --app-dir backend
```

**2. Start the interface** in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

### Without a second server

`npm run build` writes the finished interface to `dist/`. The Python server then serves it together with the API at <http://127.0.0.1:8000>. Use this for a presentation.

### Settings

The defaults work when both servers run on one computer. Otherwise copy `.env.example` to `.env`:

| Variable | Meaning | Default |
|---|---|---|
| `BACKEND_URL` | Where `npm run dev` finds the Python server | `http://127.0.0.1:8000` |
| `VITE_API_BASE_URL` | API address, only if the built interface is hosted somewhere else | same address |

## What the interface needs from the backend

Every request is in `src/services/searchService.js`. If an address or a field changes, that is the file to edit. The running server documents all fields at <http://127.0.0.1:8000/docs>.

| Request | Used for |
|---|---|
| `GET /api/stats` | Figures on the home page; also says whether the index is still loading |
| `POST /api/search` with `{ "query": "artificial intelligence" }` | Normal search |
| `POST /api/search/wildcard` with `{ "pattern": "comput*" }` | Wildcard search; the pattern is sent exactly as typed |
| `GET /api/documents/:id` | One document; `?q=...&mode=...` adds score and matched words |
| `GET /api/documents/:id/passages` | Text shown while the pointer moves along the waveform of a result |
| `GET /api/directory` | Word suggestions on the home page |
| `GET /api/archive` | Where every article stands |
| `GET /api/preview?q=...&mode=...` | Matches and the five best pages while a query is typed; not counted as a search |
| `GET /api/documents/:id/score?q=...&mode=...` | Every number in the document's score, for the score window |
| `GET /api/terms/:word` | What the index holds for one word, on the Index page |
| `GET /api/explain` | The step by step example on the About page |
| `POST /api/reload` | "Check again" after the data files were missing |

Both searches also accept `page`, `page_size` and `sort` (`relevance`, `title`, `longest`, `shortest`). They answer with:

```json
{
  "query": "artificial intelligence",
  "total_results": 1103,
  "search_time": 0.129,
  "results": [
    {
      "doc_id": 9,
      "title": "Artificial intelligence",
      "url": "https://en.wikipedia.org/wiki/Artificial_intelligence",
      "score": 1047.05,
      "snippet": "..."
    }
  ]
}
```

`search_time` is in seconds. The full answer holds more fields:

- `groups`: each query word or pattern with the words it matched and its number of documents.
- `opening` (per result): the start of the article, printed on its page in the archive.
- `tokens`: how the query was split, including skipped words.
- `parts` (per result): the share of each query word in the score.
- `strip` (per result): where the words occur, as `[group, position, count]`. Positions run from 0 to 479: `STRIP_BINS` in the backend and `PROFILE_BINS` in `src/components/Profile.jsx` are both 480 and must stay equal.

Errors use the HTTP status and `{ "detail": "text shown to the user" }`.

## Where things are

```text
src/
├── App.jsx          routes
├── components/      search bar, result card, waveform (Profile), suggestions, ...
├── context/         theme, server state and figures
├── hooks/           searching, caching, history, stepping through matches
├── stage/           the 3D scene: archive.js (the sheets), page.js (printed pages), scene.js (camera, movement), store.js (what pages ask for)
├── pages/           Home, SearchResults, DocumentDetails, IndexExplorer, About, NotFound
├── services/        searchService.js: every request to the backend
└── utils/           formatting, colours, reading and checking queries
```

| Address | Page |
|---|---|
| `/` | Home |
| `/search?q=comput*&mode=wildcard&sort=title&page=2` | Results |
| `/document/9?q=artificial+intelligence` | One document |
| `/index?w=learning` | What the inverted index holds for one word |
| `/about` | How a query is processed, and the ranking formula |

Search history and a theme chosen with the switch are kept in the browser's localStorage. Until a theme is chosen, the page follows the device's light or dark setting.

## The archive

`backend/app/data/map.json` holds the place of every article. It was worked out from the words the articles share (TF-IDF, then SVD and t-SNE). It only has to be built again when the collection changes:

```powershell
pip install numpy scipy scikit-learn
python scripts/build_map.py
```

Without a fitting map, articles are spread evenly. Without WebGL the pages work the same, on a plain background.

Visitors whose system asks for less motion get a still archive, and so do computers without a graphics card. A still archive is only drawn when something changes.

The interface is black and white; the only colours are the highlighters, one per query word. They are set as `--mark-0` to `--mark-5` in `src/index.css`.

## Keyboard

| Key | Action |
|---|---|
| `/` | Go to the search box |
| `↓` | From the home search box to the suggested words; then the arrow keys move |
| `Tab`, then `Enter` | Skip the top bar and go to the content |
| `n`, `p` | Next and previous match in a document |

## Check before committing

```powershell
npm run lint
npm run build
npm test
```

`npm test` opens the built interface in Microsoft Edge and goes through it like a visitor. It needs the Python server running at <http://127.0.0.1:8000> with the full data. `$env:BROWSER = "chrome"` uses Chrome instead. The tests are in `tests/interface.spec.js`.
