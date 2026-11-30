# Automated Job Search & Cover Letter Generator with Match Scoring

An n8n automation that runs daily, fetches job listings from Google Jobs,
scores each one against my profile using Gemini embeddings, writes a tailored
cover letter with Gemini, logs everything to Google Sheets, and emails me the
top matches.

**Workflow export:** [n8n_job_auto.json](n8n_job_auto.json)

## Features
- **Scheduled trigger**: runs every day at 10:00 AM IST
- **Job fetch**: Google Jobs results via SerpAPI
- **Normalization**: standard fields (title, company, location, description, URL, posted date)
- **Match scoring (0-100)**: Gemini embeddings and cosine similarity between my profile and each job description
- **Cover letter generation**: a short (under 150 words) letter per job, written by Gemini from my profile
- **Google Sheets tracking**: every job, score and letter is appended to a sheet
- **Email digest**: the top 5 matches (title, company, location, score, link) sent via Gmail

## Workflow

```mermaid
flowchart LR
    A[Schedule Trigger] --> B[SerpAPI Jobs]
    M[Manual Trigger] --> B
    B --> C[Normalize Jobs]
    C --> D[Score]
    D --> E[Cover Letter]
    E --> F[Combine]
    F --> G[Google Sheets]
    F --> H[Top 5 HTML]
    H --> I[Gmail]
```

![n8n workflow]<img width="657" height="227" alt="workflownew" src="https://github.com/user-attachments/assets/60cb89e9-b391-4530-861b-05525399676b" />


## Tech Stack

| Component | Technology |
|---|---|
| Orchestration | n8n |
| Job search | SerpAPI (Google Jobs) |
| Scoring and generation | Google Gemini (embeddings and text models) |
| Microservice | FastAPI (Python) |
| Storage | Google Sheets |
| Notifications | Gmail via n8n |

## Repository Structure

```
.
├── app/main.py                       FastAPI service (/score, /cover-letter, /extract-profile)
├── prompts/cover_letter.txt          Gemini prompt for cover letters
├── prompts/profile_extraction.txt    Gemini prompt for resume-to-JSON extraction
├── profile/profile.txt               My profile used for matching
├── n8n_job_auto.json                 Exported n8n workflow
├── screenshots/                      Workflow, sheet, email and API screenshots
├── requirements.txt
├── .env.example
└── README.md
```

## API Endpoints

| Endpoint | Purpose |
|---|---|
| `POST /score` | Takes a job description, returns a 0-100 match score |
| `POST /cover-letter` | Takes title, company and description, returns a cover letter |
| `POST /extract-profile` | Takes resume text, returns structured JSON (skills, tools, projects) |
| `GET /health` | Health check |

### How scoring works
Gemini embeds my profile and the job description. The cosine similarity of the
two vectors is rescaled linearly to 0-100, because raw cosine values cluster in
a narrow band.

### Model fallback
The free tier has daily and per-minute limits that differ per model. `/cover-letter`
tries these models in order and moves to the next on any error:
`gemini-3.5-flash-lite`, `gemini-3.7-flash`, `gemini-3.6-flash`, `gemini-2.5-flash`, `gemini-3.8-flash`.

## Prerequisites
- Python 3.10+
- Node.js 22 (n8n does not install cleanly on newer versions)
- Gemini API key from [Google AI Studio](https://aistudio.google.com)
- SerpAPI key from [serpapi.com](https://serpapi.com)
- A Google account (Sheets and Gmail) with an OAuth client from Google Cloud Console

## Run Locally

### 1. Clone and install
```bash
git clone https://github.com/YOUR_USERNAME/job-automation.git
cd job-automation
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure
```bash
copy .env.example .env         # Mac/Linux: cp .env.example .env
```
Put your Gemini key in `.env`, then edit `profile/profile.txt` with your own skills and target roles.

### 3. Start the API
```bash
python -m uvicorn app.main:app --reload --port 8000
```
Test it at http://127.0.0.1:8000/docs

![API docs]<img width="899" height="305" alt="host" src="https://github.com/user-attachments/assets/6ad65a47-06e6-4b8d-82b7-b11bb18a2a6b" />


### 4. Start n8n
```bash
npm install -g n8n
n8n start
```
Open http://localhost:5678 and:
1. Import `n8n_job_auto.json` (menu, then Import from File)
2. Create Google credentials for **Google Sheets** and **Gmail** (OAuth client ID and secret from Google Cloud Console; add yourself as a test user)
3. In the `SERPAPI JOBS` node, replace `YOUR_KEY` with your SerpAPI key
4. In the `google sheet` node, select your own sheet with the headers
   `title, company, location, posted, url, score, cover_letter`
5. In the `Send a message` node, set your email address
6. Use `http://127.0.0.1:8000` for the API URLs (not `localhost`; on newer Node versions `localhost` can fail)
7. Click **Execute workflow**, or activate it for the daily 10:00 AM IST schedule

## Sample Output

**Google Sheet**


<img width="899" height="305" alt="host" src="https://github.com/user-attachments/assets/1ae95874-1381-4024-8c0b-db6a8f394f53" />


**Email digest**

<img width="889" height="432" alt="emailss" src="https://github.com/user-attachments/assets/d62e50d5-f049-41c7-be3f-08bf9005e0d2" />


## Challenges and Solutions

| Challenge | Solution |
|---|---|
| Gemini free-tier quota and 503 overload errors | Added an ordered model fallback in the API; reduced jobs per run and used batching in n8n |
| Narrow cosine similarity range | Linear rescaling to 0-100 |
| Long, messy job descriptions | Strip HTML and truncate before embedding and generation |
| n8n would not install on the newest Node version | Used Node 22 |
| n8n could not reach the API on `localhost` | Used `127.0.0.1` |
| Item data lost after HTTP nodes | Referenced earlier nodes with `$('Node').item` in a Combine node |

## Limitations and Future Work
- Free-tier limits cap each run at a few jobs
- No deduplication of jobs across days yet
- Could add JSearch (Indeed) as a second source
- Could combine embeddings with extracted-skill matching

## Author
YOUR NAME, [GitHub](https://github.com/YOUR_USERNAME)
