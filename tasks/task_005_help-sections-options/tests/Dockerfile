# Verifier image: only the test runner. The task's tests/ directory is
# copied to /tests; /app (the agent environment) is mounted at run time.
FROM python:3.12-slim

RUN pip install --no-cache-dir "pytest==9.2.0"

WORKDIR /app

COPY . /tests/
