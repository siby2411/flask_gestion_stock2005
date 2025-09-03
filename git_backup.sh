#!/bin/bash

# --- Automated Git Backup Script ---

# 1. Variables
# Set the path to your Flask project directory
GIT_DIR="/home/siby/flask"

# Set the name of your main branch
BRANCH_NAME="master"

# 2. Go to the project directory
cd "$GIT_DIR"

# 3. Add all changes
# This stages all modified, new, and deleted files for commit
git add .

# 4. Check for changes before committing
# The 'git status --porcelain' command returns nothing if there are no changes.
if [ -z "$(git status --porcelain)" ]; then
    echo "$(date): No changes to commit. Repository is up-to-date."
else
    # 5. Commit with a timestamped message
    COMMIT_MESSAGE="Automated backup - $(date +"%Y-%m-%d %H:%M:%S")"
    git commit -m "$COMMIT_MESSAGE"

    # 6. Push to the remote repository
    echo "$(date): Pushing changes to remote repository..."
    git push origin "$BRANCH_NAME"

    if [ $? -eq 0 ]; then
        echo "$(date): Git backup successful!"
    else
        echo "$(date): Git backup failed. Check your network or SSH key."
        exit 1
    fi
fi
