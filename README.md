# NEXUS, Phase 1: core infrastructure

## Run (Windows PowerShell, inside this folder)

&#x20;   py -3.13 -m venv .venv
.venv\\Scripts\\python -m pip install -r requirements.txt
.venv\\Scripts\\python -m pytest
.venv\\Scripts\\python -m uvicorn app.main:app



Open http://127.0.0.1:8000/docs to add facts, jobs and applications.

## Design

* SQLite through the standard library: one file (nexus.db), little memory use.
* A conflicting fact is refused unless you send `replace: true`.
* Duplicate jobs are matched on company + title + location.
* An application must be `approved` before it can be marked `submitted`.
NEXUS does not submit anything itself yet; you record what you sent.
* No login: keep it on 127.0.0.1 and do not expose it to a network.

## Done when

Tests pass, and you can record a real application and see it in /stats.

## Next

\## AI Provider

\- Gemini API handles job matching, cover letter generation and CV fact extraction.

\- Configure the provider using `.env`.

\- `GEMINI\\\_API\\\_KEY` stores the API key.

\- `NEXUS\\\_AI\\\_PROVIDER=gemini` selects Gemini.

\- `GEMINI\\\_MODEL` selects the Gemini model.

\- AI-generated results must be reviewed before use.

\- CV facts are proposed for review and are never saved automatically.



\## Database backup and recovery



NEXUS uses SQLite for persistent application data.



\### Creating a backup



Run:



&#x20;   python -c "from app.backup import create\_backup; print(create\_backup())"



Backups are stored in the project's `backups/` directory.



Each backup receives a timestamped filename and undergoes an SQLite integrity check.



\### Restoring a backup



1\. Stop the NEXUS server.

2\. Close other processes connected to the database.

3\. Run:



&#x20;   python -c "from app.backup import restore\_backup; print(restore\_backup(r'PATH\_TO\_BACKUP'))"



4\. Replace `PATH\_TO\_BACKUP` with the actual backup file path.

5\. Restart NEXUS and verify your data.



\### Backup security



\- Never commit database backups to Git.

\- Store important backups securely.

\- Do not share database backups publicly.

\- Verify backups before relying on them for recovery.
