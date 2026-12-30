# NEXUS

**An adaptive, semi-autonomous job application agent.**

NEXUS is being built to take the repetitive work out of applying for jobs. It will discover opportunities, assess how well they match a candidate's profile, prepare application materials, answer recruitment questions using verified candidate information, assist with permitted application workflows, and track outcomes.

The goal is not simply to manage applications. The goal is to build a reliable agent that can carry an application through the workflow while knowing when it needs the candidate's input.

> **Current release:** V1.0 — Lightweight Foundation
>
> **V1 target:** 31 January 2027
> **Status:** Under active development

---

## What NEXUS is working towards

- **Discover opportunities** from supported job sources and identify duplicates.
- **Understand candidate profiles** using information supplied and confirmed by the candidate.
- **Evaluate suitability** through job matching and skill-gap analysis.
- **Prepare applications** with tailored CV content, cover letters and recruitment-question answers.
- **Assist with application workflows** using supported and permitted routes.
- **Keep the candidate in control:** explicit approval is required before every external job application is finally submitted.
- **Improve in a controlled way** by using corrections and feedback without silently changing its own source code or inventing candidate information.

When information is missing, a question is unfamiliar, or confidence is insufficient, NEXUS should ask rather than guess. It will not bypass CAPTCHAs or other website security controls.

## Development roadmap

NEXUS is planned as five progressive releases. Each version builds on the previous one. A version is not considered complete just because its features have been started: it must be usable, tested, and stable against its acceptance criteria before work moves to the next major version.

| Version | Focus | Intended outcome |
| --- | --- | --- |
| **V1.0** | Lightweight Foundation | A usable end-to-end job application workflow with essential AI assistance and controlled submission. |
| **V2.0** | Enhanced Intelligence | Stronger reasoning, context handling and recruitment-question support. |
| **V3.0** | Adaptive Learning | Controlled improvement from user corrections, feedback and previous application outcomes. |
| **V4.0** | Advanced Automation | Broader handling of supported recruitment workflows and integrations. |
| **V5.0** | Mature Agent | A more capable, reliable and adaptable job application agent. |

See [ROADMAP.md](ROADMAP.md) for the release objectives and completion gates.

## V1.0 — Lightweight Foundation

**Target date: 31 January 2027**

V1 is the first complete product, not a throwaway prototype. It will stay lightweight, but it must do useful work reliably.

### V1 objectives

- Maintain a candidate profile based on user-provided information.
- Discover and store jobs from supported sources, with duplicate detection.
- Match jobs against the candidate profile and explain skill gaps.
- Prepare application materials, including cover-letter drafts and CV-content proposals.
- Answer supported application questions using candidate facts; request input when an answer cannot be established truthfully.
- Support a defined, permitted application route and provide a clear fallback when a route cannot be handled.
- Require explicit candidate approval before every final external submission.
- Track application status and outcomes.
- Provide a basic interface for using the workflow.

### V1 release gate

V1 is ready to release when its agreed acceptance scenarios pass, the automated test suite passes, the core workflow has been exercised end to end, known limitations are documented, and no unresolved critical defects remain. V2 does not begin until this gate is met.

## Current capabilities

The codebase currently includes a FastAPI and SQLite backend, candidate-fact storage, job and application records, job matching and skill-gap analysis, cover-letter drafting, CV fact proposals, job discovery and screening components, and automated tests. These components are still being integrated and validated as a complete workflow; their presence does not mean V1 is finished.

## Technology

- Python 3.13
- FastAPI
- SQLite
- Gemini API (current AI provider)
- Pytest

The architecture is intentionally modular so components and providers can be improved without changing NEXUS's core purpose.

## Run locally

1. Create a virtual environment:

   `py -3.13 -m venv .venv`

2. Install dependencies:

   `.venv\Scripts\python -m pip install -r requirements.txt`

3. Configure your private `.env` file with the required settings.

4. Run the tests:

   `.venv\Scripts\python -m pytest`

5. Start the API:

   `.venv\Scripts\python -m uvicorn app.main:app`

## Security and candidate control

- Never commit API keys, passwords, personal profile data or database files.
- Keep `.env` private.
- Never fabricate candidate qualifications, employment history or application answers.
- Ask the candidate when required information is missing or uncertain.
- Require explicit approval before every external job submission.
- Do not bypass CAPTCHAs, access controls or website security measures.

## Project status

NEXUS is under active development. The immediate priority is to complete and stabilise V1.0 before expanding the system in later releases.
