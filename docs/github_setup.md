# Setting up the repository (Yaneth, one time – about 10 minutes)

## 1. Create the repository
1. Go to https://github.com/new (logged in as `projectswyaneth`).
2. Repository name: `ngn-5g-ai-monitoring`. Description: "EE3363 NGN – AI-driven 5G network monitoring".
3. Choose **Private** (recommended for coursework; you can make it public after grading for your portfolio).
4. Do **not** tick "Add a README" (we already have one). Click **Create repository**.

## 2. Upload the starter kit
Unzip the kit on your laptop, open a terminal (Git Bash or WSL) inside the folder and run:

```bash
git init
git add .
git commit -m "Starter kit: structure, scripts, docs"
git branch -M main
git remote add origin https://github.com/projectswyaneth/ngn-5g-ai-monitoring.git
git push -u origin main
```

(GitHub will ask you to sign in in the browser the first time.)
Prefer buttons? Use **GitHub Desktop** → File → Add local repository → Publish.

## 3. Invite the team
Repository → **Settings → Collaborators → Add people** → enter each friend's GitHub username. They accept the email invite.

## 4. Protect `main` (optional but good practice)
Settings → Branches → Add rule for `main` → "Require a pull request before merging".

## 5. Create the shared data folder
Google Drive → new folder `NGN-data` with subfolders `external/`, `raw/`, `processed/` → Share with the team (Editor).

## 6. Make the team board (optional)
Repository → **Projects** → New project → Board. Add one card per task from the role cards; move cards To do → In progress → Done.
