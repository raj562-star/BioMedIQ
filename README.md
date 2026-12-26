# BioMedIQ (phase 3)
## Run on Windows (PowerShell)
1. Install Python 3.12 and PostgreSQL (postgresql.org), remembering the postgres password. In "SQL Shell (psql)" run: `CREATE DATABASE biomediq;`
2. In this folder:

       py -m venv .venv
       .\.venv\Scripts\python -m pip install -r requirements.txt
       copy .env.example .env
       notepad .env            # set DB_PASSWORD and SECRET_KEY
       .\.venv\Scripts\python manage.py migrate
       .\.venv\Scripts\python manage.py createsuperuser
       .\.venv\Scripts\python manage.py test core
       .\.venv\Scripts\python manage.py runserver
3. Open http://127.0.0.1:8000. At /admin/ add departments and set each user's role. API: /api/equipment/ (log in first; only admins can write).

## Status
Done: models, role logins, equipment, maintenance workflow, manual upload and indexing, RAG assistant.

AI setup: put a free Gemini API key in GEMINI_API_KEY in .env. Use a Google AI Studio project with billing off. Model: gemini-3.5-flash-lite. Free-tier content may be used by Google to improve its products, so use no confidential or patient data. The first upload downloads the embedding model.
Remaining: other REST APIs, fuller tests, diagrams, API documentation, viva notes, predictive maintenance.
