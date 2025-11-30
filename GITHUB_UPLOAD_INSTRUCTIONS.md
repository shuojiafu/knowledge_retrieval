# Instructions to Upload to GitHub

Your repository is ready to be uploaded! Follow these steps:

## Step 1: Create a New GitHub Repository

1. Go to https://github.com/new
2. Repository name: `knowledge_retrieval` (or your preferred name)
3. Description: "AI-Powered Knowledge Retrieval System with Natural Language Query Support"
4. Keep it **Public** or **Private** (your choice)
5. **DO NOT** initialize with README, .gitignore, or license (we already have these)
6. Click "Create repository"

## Step 2: Push Your Code to GitHub

After creating the repository, GitHub will show you commands. Use these:

```bash
# Add the GitHub remote (replace USERNAME with your GitHub username)
git remote add origin https://github.com/USERNAME/knowledge_retrieval.git

# Or if using SSH:
# git remote add origin git@github.com:USERNAME/knowledge_retrieval.git

# Push to GitHub
git branch -M main
git push -u origin main
```

## Step 3: Verify Upload

Go to your repository URL:
```
https://github.com/USERNAME/knowledge_retrieval
```

You should see all your files!

## Current Repository Status

✅ Git repository initialized
✅ All files committed (2 commits)
✅ .gitignore configured (excludes .env, logs, etc.)
✅ README.md updated with AI summary features

## Important: Protect Your Secrets

The `.gitignore` file is configured to exclude:
- `.env` files (contains Azure API keys)
- `query_logs.json` and `session_queries.json`
- Python cache and temporary files

**Always verify that `.env` is NOT uploaded to GitHub!**

You can check with:
```bash
git status
```

If you see `.env` in the list, remove it:
```bash
git rm --cached .env
git commit -m "Remove .env from tracking"
```

## Optional: Set Up Git Username

If you see warnings about username/email, configure them:
```bash
git config --global user.name "Your Name"
git config --global user.email "your.email@example.com"
```

Then fix the author for existing commits:
```bash
git commit --amend --reset-author
```

---

Ready to upload! Follow the steps above to push to GitHub.
