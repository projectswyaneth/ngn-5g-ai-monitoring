# Git guide for our team (simple version)

## One-time setup

1. Create a free GitHub account (if you do not have one) and send your username to Yaneth.
2. Accept the email invitation to the repository.
3. Install Git (https://git-scm.com) – on Windows also tick "Git Bash". Or use **GitHub Desktop** if you prefer buttons.
4. Tell Git who you are:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

5. Download the project:

```bash
git clone https://github.com/<owner>/ngn-5g-ai-monitoring.git
```

## Every time you work

```bash
git checkout main
git pull                          # get everyone's latest work
git checkout -b feature/my-task   # make your own branch (only the first time for a task)
# ... edit files ...
git add .
git commit -m "Short message: what you changed"
git push -u origin feature/my-task
```

Then on GitHub click **Compare & pull request**, write what you did, and ask one teammate to review. After approval, click **Merge**.

## Golden rules

- Pull before you start, commit small and often.
- Never commit data files, passwords or API keys (the `.gitignore` already blocks common data files).
- Only edit your own folder unless you agreed with the owner.
- If Git shows a "conflict", do not panic – ask in the group chat.

## Branch names

`feature/network-setup`, `feature/preprocessing-cgad`, `feature/xgboost`, `feature/rag-assistant`, `feature/dashboard`, `fix/...`
