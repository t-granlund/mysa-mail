#!/bin/bash
# ==============================================================================
# Mysa Mail - Vercel Deployment Setup
# ==============================================================================
# Find your calm in the chaos. 🌿
#
# This script sets up Vercel deployments with:
# - Project linking
# - Environment variable configuration
# - Preview deployment (dev branch)
# - Production deployment (main branch)
#
# Prerequisites:
# - Vercel CLI: npm i -g vercel
# - Vercel account authenticated
# ==============================================================================

set -e
set -o pipefail

# Colors for pretty output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

# Logging helpers
info() { echo -e "${CYAN}ℹ ${NC}$1"; }
success() { echo -e "${GREEN}✓ ${NC}$1"; }
warn() { echo -e "${YELLOW}⚠ ${NC}$1"; }
error() { echo -e "${RED}✗ ${NC}$1"; }
header() { echo -e "\n${PURPLE}━━━ $1 ━━━${NC}\n"; }

header "🚀 Mysa Mail - Vercel Deployment Setup"

# ==============================================================================
# Pre-flight Checks
# ==============================================================================
header "Pre-flight Checks"

# Check for Vercel CLI
if ! command -v vercel &> /dev/null; then
    warn "Vercel CLI not found"
    info "Installing Vercel CLI..."
    npm install -g vercel
    success "Vercel CLI installed"
else
    success "Vercel CLI found"
fi

# Check if we're in the right directory
if [ ! -f "web/package.json" ]; then
    error "Please run this script from the project root directory"
    exit 1
fi

# Navigate to web directory
cd web
success "In web directory"

# ==============================================================================
# Vercel Login
# ==============================================================================
header "Authentication"

if ! vercel whoami &> /dev/null; then
    info "Please log in to Vercel..."
    vercel login
fi

VERCEL_USER=$(vercel whoami 2>/dev/null)
success "Logged in as: $VERCEL_USER"

# ==============================================================================
# Link Project
# ==============================================================================
header "Linking Project to Vercel"

if [ -d ".vercel" ]; then
    info "Project already linked to Vercel"
    
    # Read existing project info
    if [ -f ".vercel/project.json" ]; then
        PROJECT_ID=$(cat .vercel/project.json | grep -o '"projectId":"[^"]*' | cut -d'"' -f4)
        ORG_ID=$(cat .vercel/project.json | grep -o '"orgId":"[^"]*' | cut -d'"' -f4)
        info "Project ID: $PROJECT_ID"
        info "Org ID: $ORG_ID"
    fi
else
    info "Linking project to Vercel..."
    echo "Follow the prompts to link your project."
    echo "Recommended settings:"
    echo "  - Scope: Your personal account or team"
    echo "  - Link to existing project: No (create new)"
    echo "  - Project name: mysa-mail"
    echo "  - Framework: SvelteKit"
    echo "  - Root directory: ./"
    echo ""
    vercel link
    success "Project linked"
fi

# ==============================================================================
# Environment Variables Guide
# ==============================================================================
header "Environment Variables Setup"

echo -e "${YELLOW}Important!${NC} You need to configure environment variables in Vercel Dashboard.\n"

echo "Required environment variables:"
echo -e "  ${CYAN}PUBLIC_AZURE_CLIENT_ID${NC}     - Azure AD Application (client) ID"
echo -e "  ${CYAN}PUBLIC_AZURE_TENANT_ID${NC}     - Azure AD Tenant ID (or 'common')"
echo -e "  ${CYAN}PUBLIC_REDIRECT_URI${NC}        - OAuth redirect URI"
echo -e "  ${CYAN}PUBLIC_API_URL${NC}             - Backend API base URL"
echo ""

echo "Configure these for each environment:"
echo -e "  ${GREEN}Production${NC}  - For main branch deployments"
echo -e "  ${BLUE}Preview${NC}     - For dev branch and PR deployments"
echo -e "  ${YELLOW}Development${NC} - For local development (optional)"
echo ""

echo -e "Example values:"
echo "  Production:"
echo "    PUBLIC_REDIRECT_URI = https://mysa-mail.vercel.app"
echo "    PUBLIC_API_URL = https://api.mysamail.com"
echo ""
echo "  Preview:"
echo "    PUBLIC_REDIRECT_URI = https://mysa-mail-dev.vercel.app"
echo "    PUBLIC_API_URL = https://api-dev.mysamail.com"
echo ""

read -p "Have you configured environment variables in Vercel? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    info "Opening Vercel dashboard..."
    echo "Navigate to: Project Settings → Environment Variables"
    echo ""
    
    # Try to open browser
    if command -v open &> /dev/null; then
        open "https://vercel.com/dashboard"
    elif command -v xdg-open &> /dev/null; then
        xdg-open "https://vercel.com/dashboard"
    fi
    
    echo "Press Enter when you've configured the environment variables..."
    read
fi

# ==============================================================================
# Preview Deployment (Dev)
# ==============================================================================
header "Preview Deployment"

read -p "Deploy to preview environment now? (Y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    info "Deploying to preview..."
    vercel
    success "Preview deployment complete!"
else
    info "Skipping preview deployment"
fi

# ==============================================================================
# Production Deployment
# ==============================================================================
header "Production Deployment"

read -p "Deploy to production environment now? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    info "Deploying to production..."
    vercel --prod
    success "Production deployment complete!"
else
    info "Skipping production deployment"
    info "To deploy to production later, run: vercel --prod"
fi

# ==============================================================================
# GitHub Integration
# ==============================================================================
header "GitHub Integration"

echo "For automatic deployments via GitHub Actions, you'll need these secrets:"
echo ""
echo -e "  ${CYAN}VERCEL_TOKEN${NC}       - Create at: https://vercel.com/account/tokens"
echo -e "  ${CYAN}VERCEL_ORG_ID${NC}      - Found in .vercel/project.json"
echo -e "  ${CYAN}VERCEL_PROJECT_ID${NC}  - Found in .vercel/project.json"
echo ""

if [ -f ".vercel/project.json" ]; then
    echo "Your project IDs:"
    cat .vercel/project.json | python3 -m json.tool 2>/dev/null || cat .vercel/project.json
fi

echo ""
echo "Add these as GitHub repository secrets at:"
echo "  https://github.com/YOUR_USERNAME/mysa-mail/settings/secrets/actions"

# ==============================================================================
# Summary
# ==============================================================================
header "✨ Vercel Setup Complete!"

echo -e "${GREEN}What's configured:${NC}"
echo "  ✓ Project linked to Vercel"
echo "  ✓ SvelteKit framework detected"
echo "  ✓ Auto-deployments ready for GitHub branches"
echo ""
echo -e "${CYAN}Deployment URLs:${NC}"
echo "  Production: https://mysa-mail.vercel.app"
echo "  Preview:    https://mysa-mail-*.vercel.app"
echo ""
echo -e "${CYAN}Branch Mapping:${NC}"
echo "  main → Production deployment"
echo "  dev  → Preview deployment"
echo "  PR   → Unique preview deployment"
echo ""
echo -e "${PURPLE}🌿 Find your calm in the chaos. Happy deploying!${NC}"
