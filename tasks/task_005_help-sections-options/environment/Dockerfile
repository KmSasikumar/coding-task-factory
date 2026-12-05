# Environment image: pallets/click at release tag 8.5.1
# (commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1). The commit is pinned twice: the checkout below
# verifies HEAD equals the recorded base_commit, and task.toml records
# the same hash under [metadata] base_commit.
FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN git clone https://github.com/pallets/click.git . \
    && git checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
    && test "$(git rev-parse HEAD)" = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"

# flit_core is click's build backend (pyproject [build-system]); install
# it explicitly so the editable install is deterministic.
RUN pip install --no-cache-dir "flit_core==3.12.0" \
    && pip install --no-cache-dir -e . "pytest==9.2.0"
