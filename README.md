# PortAI — RoboAdvisor Chatbot

## Quick Start

### Backend Setup

1. **Install Dependencies**
   ```bash
   # Install Python dependencies
   pip install -r requirements.txt
   ```

2. **Setup Database**
   ```bash
   # Initialize database schema and test data
   python backend/db/init_schema.py
   python backend/db/init_data.py
   ```

3. **Start Backend**
   ```bash
   python -m uvicorn backend.app.main:app --port 8000 --reload
   ```

### LLM Setup (Optional)

For full functionality, set up Ollama for local LLM inference:

1. **Install Ollama**
   ```bash
   # macOS
   brew install ollama
   
   # Linux
   curl -fsSL https://ollama.ai/install.sh | sh
   ```

2. **Start Ollama and Pull Model**
   ```bash
   ollama serve
   ollama pull deepseek-r1:1.5b
   ```

3. **Configure Environment**
   ```bash
   export LLM_MODEL=deepseek-r1:1.5b
   export OLLAMA_HOST=http://127.0.0.1:11434
   ```

4. **Test LLM Integration**
   ```bash
   curl http://localhost:8000/api/health/llm
   ```

See [docs/ollama-setup.md](docs/ollama-setup.md) for detailed setup instructions.

## How can I edit this code?

There are several ways of editing your application.

**Use Lovable**

Simply visit the [Lovable Project](https://lovable.dev/projects/33ae1bc7-3455-4087-975c-90eb04c8f9a3) and start prompting.

Changes made via Lovable will be committed automatically to this repo.

**Use your preferred IDE**

If you want to work locally using your own IDE, you can clone this repo and push changes. Pushed changes will also be reflected in Lovable.

The only requirement is having Node.js & npm installed - [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating)

Follow these steps:

```sh
# Step 1: Clone the repository using the project's Git URL.
git clone <YOUR_GIT_URL>

# Step 2: Navigate to the project directory.
cd <YOUR_PROJECT_NAME>

# Step 3: Install the necessary dependencies.
npm i

# Step 4: Start the development server with auto-reloading and an instant preview.
npm run dev
```

**Edit a file directly in GitHub**

- Navigate to the desired file(s).
- Click the "Edit" button (pencil icon) at the top right of the file view.
- Make your changes and commit the changes.

**Use GitHub Codespaces**

- Navigate to the main page of your repository.
- Click on the "Code" button (green button) near the top right.
- Select the "Codespaces" tab.
- Click on "New codespace" to launch a new Codespace environment.
- Edit files directly within the Codespace and commit and push your changes once you're done.

## Tech Stack

- Frontend: Vite, TypeScript, React, shadcn-ui, Tailwind CSS
- Backend: FastAPI (planned)
- ML: Keras/TensorFlow for LSTM (planned)
- LLM: Ollama DeepSeek (planned)
- DB: SQLite

## Monorepo Transition

This repository is transitioning to a monorepo layout as per `tasks/tasks.md`.
The current UI still runs from root under `src/`. New top-level folders will
host backend, ML, LLM, data fetchers, DB, and infra. See
`docs/decisions/TASK-001.md` for details.

## How can I deploy this project?

Simply open [Lovable](https://lovable.dev/projects/33ae1bc7-3455-4087-975c-90eb04c8f9a3) and click on Share -> Publish.

## Can I connect a custom domain to my Lovable project?

Yes, you can!

To connect a domain, navigate to Project > Settings > Domains and click Connect Domain.

Read more here: [Setting up a custom domain](https://docs.lovable.dev/tips-tricks/custom-domain#step-by-step-guide)
