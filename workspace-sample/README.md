
# Sample Workspace

This directory contains sample files that demonstrate what the AI agent might create.

## Files

- **hello.py**: Simple Python script
- **index.html**: Sample web page (preview at /preview/index.html)
- **package.json**: Example Node.js project configuration

## How to Use

1. These files are placed in the shared `/workspace` volume
2. The IDE can edit them at `/ide`
3. The agent can read/write them during task execution
4. Web files can be previewed at `/preview/*`

## Testing

```bash
# Run Python script
python3 hello.py

# If you have a Node.js project:
npm install
npm start
```
