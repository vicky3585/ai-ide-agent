
FROM codercom/code-server:latest

USER root

# Install additional tools
RUN apt-get update && apt-get install -y \
    git \
    curl \
    wget \
    python3 \
    python3-pip \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Install VS Code extensions
RUN code-server --install-extension ms-python.python && \
    code-server --install-extension dbaeumer.vscode-eslint && \
    code-server --install-extension esbenp.prettier-vscode && \
    code-server --install-extension ms-azuretools.vscode-docker

# Create workspace
RUN mkdir -p /workspace && chown -R coder:coder /workspace

USER coder

WORKDIR /workspace

EXPOSE 8080
