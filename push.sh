#!/bin/bash
# Push the skill folder to GitHub
# Run this when you have network access

set -e
cd "$(dirname "$0")"
echo "Pushing skill to GitHub..."
git push -u origin main
echo "Done!"
