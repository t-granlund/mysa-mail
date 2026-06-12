#!/usr/bin/env bash
#
# setup_azure_cli.sh - Azure AD App Registration Setup for Mysa Mail
#
# This script automates the creation and configuration of an Azure AD
# application registration with Microsoft Graph API permissions.
#
# Usage: ./setup_azure_cli.sh [OPTIONS]
#
# Options:
#   -h, --help      Show this help message
#   -n, --name      App display name (default: "Mysa Mail")
#   -e, --env       Create/update .env file with credentials
#   -f, --force     Skip confirmation prompts
#   -v, --verbose   Enable verbose output
#
# Requirements:
#   - Azure CLI (az) installed and in PATH
#   - Active Azure subscription
#   - Sufficient permissions to create app registrations
#
# Author: Mysa Mail Team
# License: MIT
#

set -euo pipefail

# =============================================================================
# CONFIGURATION
# =============================================================================

# App Registration Settings
APP_NAME="Mysa Mail"
SIGN_IN_AUDIENCE="AzureADMyOrg"  # Options: AzureADMyOrg, AzureADMultipleOrgs, AzureADandPersonalMicrosoftAccount

# Microsoft Graph API ID (constant for all tenants)
GRAPH_API_ID="00000003-0000-0000-c000-000000000000"

# Microsoft Graph Delegated Permission GUIDs
# These are well-known IDs for the Graph API permissions
MAIL_READ="570282fd-fa5c-430d-a7fd-fc8dc98a9dca"           # Mail.Read
MAIL_READWRITE="024d486e-b451-40bb-833d-3e66d98c5c73"      # Mail.ReadWrite
USER_READ="e1fe6dd8-ba31-4d61-89e7-88639da4683d"           # User.Read
GROUP_READ_ALL="5f8c59db-677d-491f-a6b8-5f174b11ec1d"      # Group.Read.All
OFFLINE_ACCESS="7427e0e9-2fba-42fe-b0c0-848c9e6a8182"      # offline_access

# Script Settings
VERBOSE=false
FORCE=false
CREATE_ENV=false
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_FILE="$PROJECT_ROOT/.env"

# =============================================================================
# COLORS & FORMATTING
# =============================================================================

# Check if we're in a terminal that supports colors
if [[ -t 1 ]] && [[ "${TERM:-}" != "dumb" ]]; then
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[0;33m'
    BLUE='\033[0;34m'
    MAGENTA='\033[0;35m'
    CYAN='\033[0;36m'
    WHITE='\033[0;37m'
    BOLD='\033[1m'
    DIM='\033[2m'
    RESET='\033[0m'
else
    RED=''
    GREEN=''
    YELLOW=''
    BLUE=''
    MAGENTA=''
    CYAN=''
    WHITE=''
    BOLD=''
    DIM=''
    RESET=''
fi

# =============================================================================
# OUTPUT FUNCTIONS
# =============================================================================

print_header() {
    echo ""
    echo -e "${BOLD}${CYAN}╔══════════════════════════════════════════════════════════════╗${RESET}"
    echo -e "${BOLD}${CYAN}║${RESET}  ${BOLD}$1${RESET}"
    echo -e "${BOLD}${CYAN}╚══════════════════════════════════════════════════════════════╝${RESET}"
    echo ""
}

print_section() {
    echo ""
    echo -e "${BOLD}${BLUE}━━━ $1 ━━━${RESET}"
    echo ""
}

print_success() {
    echo -e "${GREEN}✅ $1${RESET}"
}

print_error() {
    echo -e "${RED}❌ $1${RESET}" >&2
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${RESET}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${RESET}"
}

print_step() {
    echo -e "${MAGENTA}▶ $1${RESET}"
}

print_dim() {
    echo -e "${DIM}   $1${RESET}"
}

print_value() {
    echo -e "   ${CYAN}$1:${RESET} ${WHITE}$2${RESET}"
}

verbose() {
    if [[ "$VERBOSE" == true ]]; then
        echo -e "${DIM}[VERBOSE] $1${RESET}"
    fi
}

# =============================================================================
# SPINNER FUNCTION
# =============================================================================

SPINNER_PID=""

start_spinner() {
    local message="$1"
    local spinner_chars='⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏'
    local i=0
    
    # Only show spinner in interactive terminal
    if [[ ! -t 1 ]]; then
        echo "$message..."
        return
    fi
    
    (
        while true; do
            i=$(( (i + 1) % ${#spinner_chars} ))
            printf "\r${CYAN}%s${RESET} %s" "${spinner_chars:$i:1}" "$message"
            sleep 0.1
        done
    ) &
    SPINNER_PID=$!
    disown
}

stop_spinner() {
    local status="$1"
    local message="$2"
    
    if [[ -n "$SPINNER_PID" ]]; then
        kill "$SPINNER_PID" 2>/dev/null || true
        wait "$SPINNER_PID" 2>/dev/null || true
        SPINNER_PID=""
    fi
    
    # Clear the line
    printf "\r\033[K"
    
    if [[ "$status" == "success" ]]; then
        print_success "$message"
    elif [[ "$status" == "error" ]]; then
        print_error "$message"
    else
        print_info "$message"
    fi
}

# Cleanup spinner on exit
cleanup() {
    if [[ -n "$SPINNER_PID" ]]; then
        kill "$SPINNER_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

confirm() {
    local message="$1"
    local default="${2:-n}"
    
    if [[ "$FORCE" == true ]]; then
        return 0
    fi
    
    local prompt
    if [[ "$default" == "y" ]]; then
        prompt="[Y/n]"
    else
        prompt="[y/N]"
    fi
    
    echo -e -n "${YELLOW}❓ $message $prompt ${RESET}"
    read -r response
    
    response=${response:-$default}
    [[ "$response" =~ ^[Yy]$ ]]
}

die() {
    print_error "$1"
    exit 1
}

check_command() {
    if ! command -v "$1" &> /dev/null; then
        return 1
    fi
    return 0
}

# =============================================================================
# HELP MESSAGE
# =============================================================================

show_help() {
    cat << EOF
${BOLD}${CYAN}Mysa Mail - Azure AD App Registration Setup${RESET}

${BOLD}USAGE:${RESET}
    ./setup_azure_cli.sh [OPTIONS]

${BOLD}DESCRIPTION:${RESET}
    This script automates the creation and configuration of an Azure AD
    application registration for Mysa Mail. It sets up the necessary
    Microsoft Graph API permissions for email access.

${BOLD}OPTIONS:${RESET}
    ${GREEN}-h, --help${RESET}      Show this help message and exit
    ${GREEN}-n, --name${RESET}      Set app display name (default: "Mysa Mail")
    ${GREEN}-e, --env${RESET}       Create or update .env file with credentials
    ${GREEN}-f, --force${RESET}     Skip all confirmation prompts
    ${GREEN}-v, --verbose${RESET}   Enable verbose output for debugging

${BOLD}PERMISSIONS CONFIGURED:${RESET}
    • Mail.Read         - Read mail from all folders
    • Mail.ReadWrite    - Organize, categorize, move, flag emails
    • User.Read         - Get user profile information
    • Group.Read.All    - Access Microsoft 365 Groups mailboxes
    • offline_access    - Token refresh for persistent sessions

${BOLD}EXAMPLES:${RESET}
    # Basic setup with prompts
    ./setup_azure_cli.sh

    # Setup with custom app name and auto-create .env
    ./setup_azure_cli.sh --name "My Email App" --env

    # Fully automated (no prompts)
    ./setup_azure_cli.sh --force --env

${BOLD}REQUIREMENTS:${RESET}
    • Azure CLI (az) installed and in PATH
    • Active Azure subscription
    • Permission to create app registrations in Azure AD

${BOLD}LEARN MORE:${RESET}
    • Azure CLI: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli
    • Graph API Permissions: https://docs.microsoft.com/en-us/graph/permissions-reference

EOF
}

# =============================================================================
# PARSE ARGUMENTS
# =============================================================================

parse_args() {
    while [[ $# -gt 0 ]]; do
        case "$1" in
            -h|--help)
                show_help
                exit 0
                ;;
            -n|--name)
                APP_NAME="$2"
                shift 2
                ;;
            -e|--env)
                CREATE_ENV=true
                shift
                ;;
            -f|--force)
                FORCE=true
                shift
                ;;
            -v|--verbose)
                VERBOSE=true
                shift
                ;;
            *)
                die "Unknown option: $1. Use --help for usage."
                ;;
        esac
    done
}

# =============================================================================
# PREREQUISITE CHECKS
# =============================================================================

check_prerequisites() {
    print_section "Checking Prerequisites"
    
    # Check Azure CLI
    print_step "Checking Azure CLI installation..."
    if ! check_command az; then
        print_error "Azure CLI (az) is not installed or not in PATH"
        echo ""
        print_info "Install Azure CLI:"
        print_dim "macOS:   brew install azure-cli"
        print_dim "Ubuntu:  curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash"
        print_dim "Windows: winget install Microsoft.AzureCLI"
        print_dim "Docs:    https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
        exit 1
    fi
    
    local az_version
    az_version=$(az version --query '"azure-cli"' -o tsv 2>/dev/null || echo "unknown")
    print_success "Azure CLI is installed (version $az_version)"
    
    # Check jq for JSON parsing (optional but helpful)
    if check_command jq; then
        verbose "jq is available for JSON parsing"
    else
        print_warning "jq is not installed. Using az query instead (less pretty output)"
    fi
}

check_login_status() {
    print_section "Checking Azure Login Status"
    
    print_step "Verifying Azure authentication..."
    
    # Try to get account info
    local account_info
    if ! account_info=$(az account show 2>/dev/null); then
        print_warning "Not logged in to Azure CLI"
        echo ""
        
        if confirm "Would you like to log in now?"; then
            print_step "Opening browser for Azure login..."
            if ! az login; then
                die "Azure login failed"
            fi
            print_success "Successfully logged in to Azure"
        else
            die "Azure login is required to continue"
        fi
        
        account_info=$(az account show)
    fi
    
    print_success "Authenticated with Azure"
    
    # Display current subscription
    local sub_name sub_id tenant_id
    sub_name=$(echo "$account_info" | az account show --query 'name' -o tsv)
    sub_id=$(echo "$account_info" | az account show --query 'id' -o tsv)
    tenant_id=$(echo "$account_info" | az account show --query 'tenantId' -o tsv)
    
    echo ""
    print_info "Current Azure Context:"
    print_value "Subscription" "$sub_name"
    print_value "Subscription ID" "$sub_id"
    print_value "Tenant ID" "$tenant_id"
    
    # Store tenant ID for later
    AZURE_TENANT_ID="$tenant_id"
    
    echo ""
    if ! confirm "Use this subscription and tenant?" "y"; then
        print_info "To switch subscriptions, run: az account set --subscription <name-or-id>"
        die "Please switch to the correct subscription and run this script again"
    fi
}

# =============================================================================
# APP REGISTRATION FUNCTIONS
# =============================================================================

check_existing_app() {
    print_section "Checking for Existing App Registration"
    
    print_step "Searching for app '$APP_NAME'..."
    
    local existing_apps
    existing_apps=$(az ad app list --display-name "$APP_NAME" --query '[].{id:id, appId:appId, displayName:displayName}' -o json 2>/dev/null || echo '[]')
    
    local app_count
    app_count=$(echo "$existing_apps" | grep -c 'appId' 2>/dev/null || true)
    app_count=${app_count:-0}
    
    if [[ $app_count -gt 0 ]]; then
        print_warning "Found existing app registration(s) with name '$APP_NAME'"
        echo ""
        
        # Display existing apps - use jq-like parsing with az query instead of fragile grep
        local app_ids_list
        app_ids_list=$(az ad app list --display-name "$APP_NAME" --query '[].appId' -o tsv 2>/dev/null || true)
        if [[ -n "$app_ids_list" ]]; then
            while IFS= read -r app_id; do
                if [[ -n "$app_id" ]]; then
                    print_value "App ID" "$app_id"
                fi
            done <<< "$app_ids_list"
        fi
        
        # Get the first app's ID
        local first_app_id
        first_app_id=$(az ad app list --display-name "$APP_NAME" --query '[0].appId' -o tsv 2>/dev/null)
        
        echo ""
        echo "What would you like to do?"
        echo "  ${CYAN}1)${RESET} Use existing app (ID: $first_app_id)"
        echo "  ${CYAN}2)${RESET} Create a new app (will have different ID)"
        echo "  ${CYAN}3)${RESET} Exit and handle manually"
        echo ""
        
        if [[ "$FORCE" == true ]]; then
            print_info "Force mode: Using existing app"
            APP_ID="$first_app_id"
            APP_EXISTS=true
            return 0
        fi
        
        echo -n "Enter choice [1-3]: "
        read -r choice
        
        case "$choice" in
            1)
                APP_ID="$first_app_id"
                APP_EXISTS=true
                print_success "Using existing app: $APP_ID"
                ;;
            2)
                APP_EXISTS=false
                print_info "Will create new app registration"
                ;;
            3)
                print_info "Exiting. You can manage apps at: https://portal.azure.com/#blade/Microsoft_AAD_RegisteredApps/ApplicationsListBlade"
                exit 0
                ;;
            *)
                die "Invalid choice"
                ;;
        esac
    else
        print_success "No existing app found with name '$APP_NAME'"
        APP_EXISTS=false
    fi
}

create_app_registration() {
    if [[ "${APP_EXISTS:-false}" == true ]]; then
        print_section "Using Existing App Registration"
        print_info "App ID: $APP_ID"
        return 0
    fi
    
    print_section "Creating App Registration"
    
    print_step "Creating Azure AD app '$APP_NAME'..."
    start_spinner "Creating app registration"
    
    local create_result
    if ! create_result=$(az ad app create \
        --display-name "$APP_NAME" \
        --sign-in-audience "$SIGN_IN_AUDIENCE" \
        --query '{appId:appId, id:id}' \
        -o json 2>&1); then
        stop_spinner "error" "Failed to create app registration"
        die "Error: $create_result"
    fi
    
    APP_ID=$(echo "$create_result" | grep -o '"appId": "[^"]*"' | head -1 | cut -d'"' -f4)
    APP_OBJECT_ID=$(echo "$create_result" | grep -o '"id": "[^"]*"' | head -1 | cut -d'"' -f4)
    
    if [[ -z "$APP_ID" ]]; then
        stop_spinner "error" "Failed to parse App ID from response"
        die "Create response: $create_result"
    fi
    
    stop_spinner "success" "App registration created successfully"
    
    print_value "Application (client) ID" "$APP_ID"
    print_value "Object ID" "$APP_OBJECT_ID"
}

add_permissions() {
    print_section "Adding Microsoft Graph API Permissions"
    
    print_step "Adding delegated permissions..."
    echo ""
    
    # Build permissions string
    local permissions="$MAIL_READ=Scope $MAIL_READWRITE=Scope $USER_READ=Scope $GROUP_READ_ALL=Scope $OFFLINE_ACCESS=Scope"
    
    verbose "Permissions: $permissions"
    
    start_spinner "Adding Graph API permissions"
    
    # Add all permissions in one call
    if ! az ad app permission add \
        --id "$APP_ID" \
        --api "$GRAPH_API_ID" \
        --api-permissions $permissions \
        > /dev/null 2>&1; then
        stop_spinner "error" "Failed to add permissions"
        die "Could not add API permissions. Check if you have sufficient privileges."
    fi
    
    stop_spinner "success" "Permissions added successfully"
    
    # Display what was added
    print_info "Permissions configured:"
    print_dim "• Mail.Read - Read mail from all folders"
    print_dim "• Mail.ReadWrite - Organize, categorize, move, flag emails"
    print_dim "• User.Read - Get user profile information"
    print_dim "• Group.Read.All - Access Microsoft 365 Groups mailboxes"
    print_dim "• offline_access - Token refresh for persistent sessions"
}

grant_admin_consent() {
    print_section "Granting Admin Consent"
    
    print_warning "Admin consent is required for some permissions to take effect."
    echo ""
    
    if ! confirm "Grant admin consent for all configured permissions?"; then
        print_warning "Skipping admin consent. You can grant consent later in Azure Portal."
        print_dim "Portal URL: https://portal.azure.com/#blade/Microsoft_AAD_RegisteredApps/ApplicationMenuBlade/CallAnAPI/appId/$APP_ID"
        return 0
    fi
    
    print_step "Granting admin consent..."
    start_spinner "Processing admin consent"
    
    # Small delay to allow permissions to propagate
    sleep 2
    
    if ! az ad app permission admin-consent --id "$APP_ID" > /dev/null 2>&1; then
        stop_spinner "warning" "Admin consent command completed with warnings"
        print_warning "Admin consent may require Global Administrator privileges."
        print_info "You can grant consent manually in Azure Portal:"
        print_dim "https://portal.azure.com/#blade/Microsoft_AAD_RegisteredApps/ApplicationMenuBlade/CallAnAPI/appId/$APP_ID"
    else
        stop_spinner "success" "Admin consent granted successfully"
    fi
}

enable_public_client() {
    print_section "Enabling Public Client Flow"
    
    print_step "Enabling device code authentication..."
    start_spinner "Configuring public client"
    
    if ! az ad app update \
        --id "$APP_ID" \
        --is-fallback-public-client true \
        > /dev/null 2>&1; then
        stop_spinner "error" "Failed to enable public client flow"
        die "Could not update app configuration"
    fi
    
    stop_spinner "success" "Public client flow enabled"
    print_dim "Device code and interactive auth flows are now available"
}

# =============================================================================
# VERIFICATION
# =============================================================================

verify_configuration() {
    print_section "Verifying Configuration"
    
    print_step "Fetching current app permissions..."
    
    local permissions
    permissions=$(az ad app permission list --id "$APP_ID" -o table 2>/dev/null || echo "Unable to fetch")
    
    echo ""
    print_info "Configured Permissions:"
    echo "$permissions" | head -20
    
    # Check consent status
    echo ""
    print_step "Checking consent status..."
    
    local grants
    if grants=$(az ad app permission list-grants --id "$APP_ID" --query '[].{scope:scope}' -o tsv 2>/dev/null); then
        if [[ -n "$grants" ]]; then
            print_success "Admin consent has been granted"
            print_dim "Granted scopes: $grants"
        else
            print_warning "Admin consent may be pending"
            print_dim "Users will be prompted for consent on first login"
        fi
    else
        print_warning "Could not verify consent status"
    fi
}

# =============================================================================
# OUTPUT CONFIGURATION
# =============================================================================

output_configuration() {
    print_section "Configuration Complete! 🎉"
    
    echo -e "${BOLD}${GREEN}╔══════════════════════════════════════════════════════════════╗${RESET}"
    echo -e "${BOLD}${GREEN}║${RESET}  ${BOLD}Your Mysa Mail Azure Configuration${RESET}"
    echo -e "${BOLD}${GREEN}╠══════════════════════════════════════════════════════════════╣${RESET}"
    echo -e "${BOLD}${GREEN}║${RESET}"
    echo -e "${BOLD}${GREEN}║${RESET}  ${CYAN}AZURE_CLIENT_ID${RESET}=$APP_ID"
    echo -e "${BOLD}${GREEN}║${RESET}  ${CYAN}AZURE_TENANT_ID${RESET}=$AZURE_TENANT_ID"
    echo -e "${BOLD}${GREEN}║${RESET}"
    echo -e "${BOLD}${GREEN}╚══════════════════════════════════════════════════════════════╝${RESET}"
    
    echo ""
}

create_env_file() {
    if [[ "$CREATE_ENV" != true ]]; then
        if ! confirm "Would you like to create/update the .env file?"; then
            print_info "Skipping .env file creation"
            return 0
        fi
    fi
    
    print_section "Updating Environment File"
    
    local env_content=""
    local backup_file=""
    
    # Check if .env exists
    if [[ -f "$ENV_FILE" ]]; then
        print_info "Existing .env file found at: $ENV_FILE"
        
        # Create backup
        backup_file="${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
        cp "$ENV_FILE" "$backup_file"
        print_dim "Backup created: $backup_file"
        
        # Read existing content
        env_content=$(cat "$ENV_FILE")
        
        # Update or add AZURE_CLIENT_ID
        if grep -q "^AZURE_CLIENT_ID=" "$ENV_FILE"; then
            sed -i.tmp "s/^AZURE_CLIENT_ID=.*/AZURE_CLIENT_ID=$APP_ID/" "$ENV_FILE"
            rm -f "${ENV_FILE}.tmp"
            print_success "Updated AZURE_CLIENT_ID"
        else
            echo "AZURE_CLIENT_ID=$APP_ID" >> "$ENV_FILE"
            print_success "Added AZURE_CLIENT_ID"
        fi
        
        # Update or add AZURE_TENANT_ID
        if grep -q "^AZURE_TENANT_ID=" "$ENV_FILE"; then
            sed -i.tmp "s/^AZURE_TENANT_ID=.*/AZURE_TENANT_ID=$AZURE_TENANT_ID/" "$ENV_FILE"
            rm -f "${ENV_FILE}.tmp"
            print_success "Updated AZURE_TENANT_ID"
        else
            echo "AZURE_TENANT_ID=$AZURE_TENANT_ID" >> "$ENV_FILE"
            print_success "Added AZURE_TENANT_ID"
        fi
    else
        # Create new .env file
        cat > "$ENV_FILE" << EOF
# Mysa Mail Configuration
# Generated by setup_azure_cli.sh on $(date)

# Azure AD App Registration
AZURE_CLIENT_ID=$APP_ID
AZURE_TENANT_ID=$AZURE_TENANT_ID

# Add your other configuration below:
# OPENAI_API_KEY=your_openai_api_key
# LOG_LEVEL=INFO
EOF
        print_success "Created new .env file at: $ENV_FILE"
    fi
    
    echo ""
    print_info "Current .env Azure settings:"
    grep -E "^AZURE_" "$ENV_FILE" | while read -r line; do
        print_dim "$line"
    done
}

# =============================================================================
# SUMMARY
# =============================================================================

print_summary() {
    print_header "🧘 Mysa Mail Setup Complete!"
    
    echo -e "${BOLD}What was configured:${RESET}"
    echo ""
    print_success "Azure AD App Registration: $APP_NAME"
    print_success "Application (client) ID: $APP_ID"
    print_success "Tenant ID: $AZURE_TENANT_ID"
    print_success "Public client flow enabled (device code auth)"
    print_success "Microsoft Graph permissions configured"
    
    echo ""
    echo -e "${BOLD}Next Steps:${RESET}"
    echo ""
    print_dim "1. Ensure your .env file has the correct values"
    print_dim "2. Run the auth flow: python scripts/auth_flow.py"
    print_dim "3. Start using Mysa Mail!"
    
    echo ""
    echo -e "${BOLD}Useful Links:${RESET}"
    echo ""
    print_dim "• Azure Portal App Registration:"
    print_dim "  https://portal.azure.com/#blade/Microsoft_AAD_RegisteredApps/ApplicationMenuBlade/Overview/appId/$APP_ID"
    print_dim ""
    print_dim "• Microsoft Graph Explorer (test your permissions):"
    print_dim "  https://developer.microsoft.com/en-us/graph/graph-explorer"
    
    echo ""
    echo -e "${GREEN}${BOLD}Find your calm in the chaos! 🧘📧${RESET}"
    echo ""
}

# =============================================================================
# MAIN
# =============================================================================

main() {
    print_header "🧘 Mysa Mail - Azure AD Setup"
    
    # Parse command line arguments
    parse_args "$@"
    
    verbose "App Name: $APP_NAME"
    verbose "Project Root: $PROJECT_ROOT"
    verbose "Env File: $ENV_FILE"
    verbose "Force Mode: $FORCE"
    verbose "Create Env: $CREATE_ENV"
    
    # Run setup steps
    check_prerequisites
    check_login_status
    check_existing_app
    create_app_registration
    add_permissions
    grant_admin_consent
    enable_public_client
    verify_configuration
    output_configuration
    create_env_file
    print_summary
}

# Run main function with all arguments
main "$@"
