
#!/bin/bash
# Setup pre-commit hooks

set -e

echo "Setting up pre-commit hooks..."

# Install pre-commit if not already installed
if ! command -v pre-commit &> /dev/null; then
    echo "Installing pre-commit..."
    pip install pre-commit
fi

# Install the git hooks
echo "Installing pre-commit git hooks..."
pre-commit install

# Run once to cache
echo "Running pre-commit on all files (this may take a while)..."
pre-commit run --all-files || echo "Some checks failed, but hooks are installed"

echo "✅ Pre-commit hooks installed successfully!"
echo ""
echo "Hooks will now run automatically on git commit."
echo "To run manually: pre-commit run --all-files"
