#!/bin/bash
# ==============================================================================
# Mysa Mail - Azure AD App Registration Setup
# ==============================================================================
# Find your calm in the chaos. 🌿
#
# This script creates Azure AD app registrations for:
# - Development environment (localhost)
# - Production environment (Vercel deployment)
#
# Prerequisites:
# - Azure CLI: brew install azure-cli
# - jq: brew install jq
# - Azure subscription with permission to create app registrations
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

header "☁️ Mysa Mail - Azure AD App Registration Setup"

# ==============================================================================
# Configuration
# ==============================================================================
DEV_APP_NAME="Mysa Mail (Development)"
PROD_APP_NAME="Mysa Mail (Production)"

DEV_REDIRECT_URIS='["http://localhost:5173", "http://localhost:5173/auth/callback"]'
PROD_REDIRECT_URI="https://mysa-mail.vercel.app"

# Microsoft Graph API ID (constant)
MS_GRAPH_API_ID="00000003-0000-0000-c000-000000000000"

# Required permissions (delegated)
# User.Read - e1fe6dd8-ba31-4d61-89e7-88639da4683d
# Mail.Read - 570282fd-fa5c-430d-a7fd-fc8dc98a9dca  
# Mail.ReadWrite - 024d486e-b451-40bb-833d-3e66d98c5c73
# Mail.Send - e383f46e-2787-4529-855e-0e479a3ffac0

# ==============================================================================
# Pre-flight Checks
# ==============================================================================
header "Pre-flight Checks"

# Check for Azure CLI
if ! command -v az &> /dev/null; then
    error "Azure CLI not found!"
    echo ""
    echo "Install it first:"
    echo "  macOS:   brew install azure-cli"
    echo "  Ubuntu:  curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash"
    echo "  Windows: winget install Microsoft.AzureCLI"
    exit 1
fi
success "Azure CLI found"

# Check for jq
if ! command -v jq &> /dev/null; then
    error "jq not found (needed for JSON parsing)!"
    echo "  Install: brew install jq (macOS) or apt install jq (Ubuntu)"
    exit 1
fi
success "jq found"

# Check Azure authentication
if ! az account show &> /dev/null; then
    warn "Not authenticated with Azure"
    info "Please log in to Azure..."
    az login
fi

AZURE_ACCOUNT=$(az account show --query '{name:name, id:id}' -o json)
ACCOUNT_NAME=$(echo $AZURE_ACCOUNT | jq -r '.name')
success "Logged into Azure: $ACCOUNT_NAME"

# Get tenant ID
TENANT_ID=$(az account show --query tenantId -o tsv)
info "Tenant ID: $TENANT_ID"

# ==============================================================================
# Production Redirect URI Input
# ==============================================================================
header "Configuration"

echo "Please confirm your production redirect URI."
echo -e "Default: ${CYAN}$PROD_REDIRECT_URI${NC}"
read -p "Production URL (press Enter for default): " CUSTOM_PROD_URI

if [ -n "$CUSTOM_PROD_URI" ]; then
    PROD_REDIRECT_URI="$CUSTOM_PROD_URI"
fi

PROD_REDIRECT_URIS="[\"$PROD_REDIRECT_URI\", \"$PROD_REDIRECT_URI/auth/callback\"]"

info "Dev redirects: $DEV_REDIRECT_URIS"
info "Prod redirects: $PROD_REDIRECT_URIS"

# ==============================================================================
# Create Development App Registration
# ==============================================================================
header "Creating Development App Registration"

# Check if dev app already exists
DEV_APP_ID=$(az ad app list --display-name "$DEV_APP_NAME" --query '[0].appId' -o tsv 2>/dev/null || echo "")

if [ -n "$DEV_APP_ID" ] && [ "$DEV_APP_ID" != "null" ]; then
    warn "Development app already exists: $DEV_APP_ID"
    read -p "Update existing app? (Y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        info "Skipping development app update"
    else
        info "Updating development app..."
        az ad app update --id "$DEV_APP_ID" \
            --web-redirect-uris "http://localhost:5173" "http://localhost:5173/auth/callback" \
            --enable-id-token-issuance true
        success "Development app updated"
    fi
else
    info "Creating development app registration..."
    
    DEV_APP=$(az ad app create \
        --display-name "$DEV_APP_NAME" \
        --sign-in-audience AzureADMyOrg \
        --web-redirect-uris "http://localhost:5173" "http://localhost:5173/auth/callback" \
        --enable-id-token-issuance true \
        --query '{appId: appId, objectId: id}' \
        -o json)
    
    DEV_APP_ID=$(echo $DEV_APP | jq -r '.appId')
    success "Created development app: $DEV_APP_ID"
fi

# ==============================================================================
# Create Production App Registration
# ==============================================================================
header "Creating Production App Registration"

# Check if prod app already exists
PROD_APP_ID=$(az ad app list --display-name "$PROD_APP_NAME" --query '[0].appId' -o tsv 2>/dev/null || echo "")

if [ -n "$PROD_APP_ID" ] && [ "$PROD_APP_ID" != "null" ]; then
    warn "Production app already exists: $PROD_APP_ID"
    read -p "Update existing app? (Y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Nn]$ ]]; then
        info "Skipping production app update"
    else
        info "Updating production app..."
        az ad app update --id "$PROD_APP_ID" \
            --web-redirect-uris "$PROD_REDIRECT_URI" "$PROD_REDIRECT_URI/auth/callback" \
            --enable-id-token-issuance true
        success "Production app updated"
    fi
else
    info "Creating production app registration..."
    
    PROD_APP=$(az ad app create \
        --display-name "$PROD_APP_NAME" \
        --sign-in-audience AzureADMyOrg \
        --web-redirect-uris "$PROD_REDIRECT_URI" "$PROD_REDIRECT_URI/auth/callback" \
        --enable-id-token-issuance true \
        --query '{appId: appId, objectId: id}' \
        -o json)
    
    PROD_APP_ID=$(echo $PROD_APP | jq -r '.appId')
    success "Created production app: $PROD_APP_ID"
fi

# ==============================================================================
# Configure API Permissions
# ==============================================================================
header "Configuring API Permissions"

info "Adding Microsoft Graph permissions to development app..."

# Add permissions to dev app
az ad app permission add --id "$DEV_APP_ID" \
    --api $MS_GRAPH_API_ID \
    --api-permissions \
        e1fe6dd8-ba31-4d61-89e7-88639da4683d=Scope \
        570282fd-fa5c-430d-a7fd-fc8dc98a9dca=Scope \
        024d486e-b451-40bb-833d-3e66d98c5c73=Scope \
        e383f46e-2787-4529-855e-0e479a3ffac0=Scope \
    2>/dev/null || warn "Permissions may already be configured"

success "Dev app permissions configured"

info "Adding Microsoft Graph permissions to production app..."

# Add permissions to prod app
az ad app permission add --id "$PROD_APP_ID" \
    --api $MS_GRAPH_API_ID \
    --api-permissions \
        e1fe6dd8-ba31-4d61-89e7-88639da4683d=Scope \
        570282fd-fa5c-430d-a7fd-fc8dc98a9dca=Scope \
        024d486e-b451-40bb-833d-3e66d98c5c73=Scope \
        e383f46e-2787-4529-855e-0e479a3ffac0=Scope \
    2>/dev/null || warn "Permissions may already be configured"

success "Prod app permissions configured"

# ==============================================================================
# Admin Consent
# ==============================================================================
header "Admin Consent"

echo "API permissions have been configured. Admin consent may be required."
echo ""
echo "The following permissions were requested:"
echo -e "  ${CYAN}User.Read${NC}      - Sign in and read user profile"
echo -e "  ${CYAN}Mail.Read${NC}      - Read user mail"
echo -e "  ${CYAN}Mail.ReadWrite${NC} - Read and write user mail"
echo -e "  ${CYAN}Mail.Send${NC}      - Send mail as user"
echo ""

read -p "Grant admin consent now? (requires admin privileges) (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    info "Granting admin consent for development app..."
    az ad app permission admin-consent --id "$DEV_APP_ID" 2>/dev/null || warn "Could not grant consent (may need tenant admin)"
    
    info "Granting admin consent for production app..."
    az ad app permission admin-consent --id "$PROD_APP_ID" 2>/dev/null || warn "Could not grant consent (may need tenant admin)"
    
    success "Admin consent granted (if you have permissions)"
else
    warn "Admin consent skipped"
    info "Users will be prompted to consent on first login"
    info "Or ask your Azure AD admin to grant consent"
fi

# ==============================================================================
# Output Summary
# ==============================================================================
header "✨ Azure AD Setup Complete!"

echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}                     SAVE THESE VALUES!                        ${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${CYAN}Azure Tenant ID:${NC}"
echo "  $TENANT_ID"
echo ""
echo -e "${BLUE}Development Environment:${NC}"
echo -e "  ${CYAN}App Name:${NC}    $DEV_APP_NAME"
echo -e "  ${CYAN}Client ID:${NC}   $DEV_APP_ID"
echo -e "  ${CYAN}Redirect:${NC}    http://localhost:5173"
echo ""
echo -e "${GREEN}Production Environment:${NC}"
echo -e "  ${CYAN}App Name:${NC}    $PROD_APP_NAME"
echo -e "  ${CYAN}Client ID:${NC}   $PROD_APP_ID"
echo -e "  ${CYAN}Redirect:${NC}    $PROD_REDIRECT_URI"
echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════════${NC}"

# ==============================================================================
# Create/Update Local .env File
# ==============================================================================
header "Environment File Generation"

ENV_CONTENT="# ==============================================================================
# Mysa Mail - Local Development Environment
# ==============================================================================
# Generated by setup_azure.sh on $(date)
# DO NOT COMMIT THIS FILE!
# ==============================================================================

# Azure AD Configuration (Development)
PUBLIC_AZURE_CLIENT_ID=$DEV_APP_ID
PUBLIC_AZURE_TENANT_ID=$TENANT_ID
PUBLIC_REDIRECT_URI=http://localhost:5173

# Backend API URL (adjust if backend runs on different port)
PUBLIC_API_URL=http://localhost:8000

# ==============================================================================
# Production Values (for reference - set these in Vercel)
# ==============================================================================
# PUBLIC_AZURE_CLIENT_ID=$PROD_APP_ID
# PUBLIC_AZURE_TENANT_ID=$TENANT_ID  
# PUBLIC_REDIRECT_URI=$PROD_REDIRECT_URI
# PUBLIC_API_URL=https://api.mysamail.com
"

if [ -d "web" ]; then
    ENV_FILE="web/.env.local"
else
    ENV_FILE=".env.local"
fi

read -p "Create $ENV_FILE with these values? (Y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    echo "$ENV_CONTENT" > "$ENV_FILE"
    success "Created $ENV_FILE"
    warn "Remember: Never commit .env files to git!"
else
    info "Skipped .env file creation"
    echo "Copy these values to your environment files manually."
fi

echo ""
echo -e "${PURPLE}🌿 Find your calm in the chaos. Azure AD is ready!${NC}"
echo ""
echo "Next steps:"
echo "  1. Verify app registrations in Azure Portal:"
echo "     https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps"
echo "  2. Add production environment variables to Vercel"
echo "  3. Test authentication flow locally"
