
FROM python:3.11-slim

# Install Node.js, npm, and other tools
RUN apt-get update && apt-get install -y \
    nodejs \
    npm \
    git \
    curl \
    wget \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Playwright dependencies
RUN apt-get update && apt-get install -y \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Create restricted user
RUN useradd -m -u 1001 -s /bin/bash sandbox && \
    mkdir -p /workspace && \
    chown -R sandbox:sandbox /workspace

# Install Python packages
RUN pip install --no-cache-dir \
    pytest \
    playwright \
    requests \
    httpx

# Install Playwright browsers (as sandbox user)
USER sandbox
RUN playwright install chromium

# Set workspace
WORKDIR /workspace

# Switch back to root for entrypoint
USER root

# Copy seccomp profile
COPY seccomp-profile.json /etc/seccomp-profile.json

# Entrypoint to run as sandbox user
ENTRYPOINT ["su", "-", "sandbox", "-c"]
CMD ["/bin/bash"]
