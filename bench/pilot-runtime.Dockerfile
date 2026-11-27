# Build ONLY from the allowlisted context in reference-pilot.md, never COPY a checkout.
FROM ubuntu:26.04
ARG CLAUDE_VERSION
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends bash ca-certificates curl tar unzip git leocad xvfb xauth poppler-utils nodejs npm && rm -rf /var/lib/apt/lists/*
RUN test -n "$CLAUDE_VERSION" && npm install -g "@anthropic-ai/claude-code@$CLAUDE_VERSION" && claude --version
WORKDIR /runtime
COPY . .
RUN sh scripts/setup-tools.sh && UV_PYTHON_INSTALL_DIR=/runtime/bin/python bin/uv sync --locked --python 3.12 --extra shape --no-install-project && rm -rf /runtime/.cache /root/.cache /root/.claude && chmod -R a+rX /runtime
ENV LDRAW_DIR=/runtime/data/ldraw
