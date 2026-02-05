# REPRODUCIBLE BUILD: ChechyLegis

This document provides instructions to build, test, and run ChechyLegis in a deterministic environment.

## Environment Requirements
- Python 3.10+
- SQLite (for local dev)
- Docker (optional, for containerized run)

## Setup Instructions
1. Clone the repository.
2. Create a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Configure environment variables in `.env` (use `.env.example` as a template).

## Quality Assurance (QA)
To run the automated tests:
```powershell
python -m pytest
python qa_pilot_chechylegis.py
```

## Building Portable Version
To generate the Windows portable executable:
```powershell
python build_portable.py
```
The output will be located in the `dist/` directory.

## Docker Deployment
To build and run the application using Docker:
```powershell
docker-compose up --build
```
Access the application at `http://localhost:8000`.
