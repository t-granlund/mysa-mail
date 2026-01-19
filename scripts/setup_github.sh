#!/bin/bash
# ==============================================================================
# Mysa Mail - GitHub Repository Setup
# ==============================================================================
# Find your calm in the chaos. 🌿
#
# This script creates and configures the GitHub repository with:
# - Proper branch structure (main + dev)
# - Branch protection rules
# - Standard .gitignore patterns
# - Initial push
#
# Prerequisites:
# - GitHub CLI (gh) installed: brew install gh
# - Authenticated with GitHub: gh auth login
# ==============================================================================

set -e  # Exit on error
set -o pipefail  # Exit on pipe failure

# Colors for pretty output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
REPO_NAME="mysa-mail"
REPO_DESC="Mysa Mail - Find your calm in the chaos. Intelligent email management with AI-powered triage."
DEFAULT_BRANCH="main"
DEV_BRANCH="dev"

# Logging helpers
info() { echo -e "${CYAN}ℹ ${NC}$1"; }
success() { echo -e "${GREEN}✓ ${NC}$1"; }
warn() { echo -e "${YELLOW}⚠ ${NC}$1"; }
error() { echo -e "${RED}✗ ${NC}$1"; }
header() { echo -e "\n${PURPLE}━━━ $1 ━━━${NC}\n"; }

header "🌿 Mysa Mail - GitHub Repository Setup"

# ==============================================================================
# Pre-flight Checks
# ==============================================================================
header "Pre-flight Checks"

# Check for gh CLI
if ! command -v gh &> /dev/null; then
    error "GitHub CLI (gh) not found!"
    echo ""
    echo "Install it first:"
    echo "  macOS:  brew install gh"
    echo "  Ubuntu: sudo apt install gh"
    echo "  Windows: winget install GitHub.cli"
    echo ""
    echo "Or visit: https://cli.github.com/"
    exit 1
fi
success "GitHub CLI found"

# Check authentication
if ! gh auth status &> /dev/null; then
    warn "Not authenticated with GitHub"
    info "Please authenticate..."
    gh auth login
fi
success "Authenticated with GitHub"

# Get current GitHub user
GH_USER=$(gh api user --jq '.login')
info "Logged in as: ${GREEN}$GH_USER${NC}"

# Check if we're in a git repository
if [ ! -d ".git" ]; then
    info "Initializing git repository..."
    git init
    success "Git repository initialized"
else
    success "Git repository exists"
fi

# ==============================================================================
# Ensure .gitignore is Comprehensive
# ==============================================================================
header "Checking .gitignore"

GITIGNORE_ADDITIONS="
# ==============================================================================
# Mysa Mail .gitignore additions
# ==============================================================================

# Environment files (NEVER commit these!)
.env
.env.local
.env.*.local
.env.production.local
.env.development.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
.venv/
venv/
ENV/

# Node
node_modules/
.npm
.pnpm-store/
*.tsbuildinfo

# SvelteKit
.svelte-kit/
build/

# IDE
.idea/
.vscode/
*.swp
*.swo
*~
.DS_Store

# Testing
.coverage
htmlcov/
.pytest_cache/
coverage/

# Databases
*.db
*.sqlite
*.sqlite3

# Logs
*.log
logs/

# Vercel
.vercel/

# Misc
*.bak
*.tmp
.cache/
"

# Check if .gitignore exists and add missing entries
if [ -f ".gitignore" ]; then
    # Check if we've already added our block
    if ! grep -q "Mysa Mail .gitignore additions" .gitignore; then
        echo "$GITIGNORE_ADDITIONS" >> .gitignore
        success "Updated .gitignore with additional patterns"
    else
        info ".gitignore already contains Mysa Mail patterns"
    fi
else
    echo "$GITIGNORE_ADDITIONS" > .gitignore
    success "Created .gitignore"
fi

# ==============================================================================
# Stage and Commit Initial Code
# ==============================================================================
header "Preparing Initial Commit"

# Add all files
info "Staging files..."
git add -A

# Check if there are changes to commit
if git diff --cached --quiet; then
    info "No changes to commit (already committed)"
else
    git commit -m "🌿 Initial commit - Mysa Mail

Find your calm in the chaos.

- Full-stack email management application
- Python/FastAPI backend with AI classification
- SvelteKit frontend with modern UI
- Microsoft Graph API integration
- Comprehensive deployment automation"
    success "Initial commit created"
fi

# ==============================================================================
# Create GitHub Repository
# ==============================================================================
header "Creating GitHub Repository"

# Check if repo already exists
if gh repo view "$GH_USER/$REPO_NAME" &> /dev/null; then
    warn "Repository $GH_USER/$REPO_NAME already exists"
    info "Adding remote origin..."
    
    # Check if remote already exists
    if git remote get-url origin &> /dev/null; then
        info "Remote 'origin' already configured"
    else
        git remote add origin "git@github.com:$GH_USER/$REPO_NAME.git"
        success "Remote 'origin' added"
    fi
else
    info "Creating new repository: $REPO_NAME"
    gh repo create "$REPO_NAME" \
        --private \
        --description "$REPO_DESC" \
        --source=. \
        --remote=origin
    success "Repository created: github.com/$GH_USER/$REPO_NAME"
fi

# ==============================================================================
# Push Main Branch
# ==============================================================================
header "Pushing to GitHub"

# Ensure we're on main branch
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "$DEFAULT_BRANCH" ]; then
    info "Switching to $DEFAULT_BRANCH branch..."
    git checkout -B "$DEFAULT_BRANCH"
fi

# Push main
info "Pushing $DEFAULT_BRANCH branch..."
git push -u origin "$DEFAULT_BRANCH"
success "Pushed $DEFAULT_BRANCH branch"

# ==============================================================================
# Create and Push Dev Branch
# ==============================================================================
header "Setting Up Dev Branch"

info "Creating $DEV_BRANCH branch..."
git checkout -b "$DEV_BRANCH" 2>/dev/null || git checkout "$DEV_BRANCH"
git push -u origin "$DEV_BRANCH"
success "Created and pushed $DEV_BRANCH branch"

# Switch back to main
git checkout "$DEFAULT_BRANCH"

# ==============================================================================
# Branch Protection Rules
# ==============================================================================
header "Configuring Branch Protection"

info "Setting up branch protection for $DEFAULT_BRANCH..."

# Note: Branch protection requires GitHub Pro or public repos
# We'll try to set it up, but handle failures gracefully
if gh api "repos/$GH_USER/$REPO_NAME/branches/$DEFAULT_BRANCH/protection" \
    --method PUT \
    --input - <<EOF 2>/dev/null
{
  "required_status_checks": {
    "strict": true,
    "contexts": ["test"]
  },
  "enforce_admins": false,
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": 1
  },
  "restrictions": null
}
EOF
then
    success "Branch protection enabled for $DEFAULT_BRANCH"
else
    warn "Could not set branch protection (requires GitHub Pro for private repos)"
    info "You can manually configure protection at:"
    echo "  https://github.com/$GH_USER/$REPO_NAME/settings/branches"
fi

# ==============================================================================
# Summary
# ==============================================================================
header "✨ Setup Complete!"

echo -e "${GREEN}Repository:${NC} https://github.com/$GH_USER/$REPO_NAME"
echo -e "${GREEN}Branches:${NC}  $DEFAULT_BRANCH (production), $DEV_BRANCH (development)"
echo ""
echo -e "${CYAN}Next Steps:${NC}"
echo "  1. Run ./scripts/setup_azure.sh to configure Azure AD apps"
echo "  2. Run ./scripts/setup_vercel.sh to deploy to Vercel"
echo "  3. Configure GitHub secrets for CI/CD:"
echo "     - VERCEL_TOKEN"
echo "     - VERCEL_ORG_ID"
echo "     - VERCEL_PROJECT_ID"
echo ""
echo -e "${PURPLE}🌿 Find your calm in the chaos. Happy coding!${NC}"
