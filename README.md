# NEXUS

A lightweight, AI-assisted job application management system built with Python and FastAPI.

## Features
- Candidate profile management
- Job discovery and duplicate detection
- AI-powered job matching and skill-gap analysis
- Cover letter drafts and CV fact proposals
- Application tracking with approval before submission.

## Technology
- Python 3.13
- FastAPI
- SQLite
- Gemini API
- Pytest

## Setup
1. Create a virtual environment: py -3.13 -m venv .venv
2. Install dependencies: .venv\Scripts\python -m pip install -r requirements.txt
3. Configure your .env file.
4. Run tests: .venv\Scripts\python -m pytest
5. Start: .venv\Scripts\python -m uvicorn app.main:app

## Security
- Never commit API keys, passwords, personal profile data or database files.
- Keep .env private.
- Application submission requires explicit user approval.

## Project Status
NEXUS is under active development.
