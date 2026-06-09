# Publish Argentina FX Intelligence to a new GitHub repository
# Prerequisites: Git and GitHub CLI (gh) installed, or use the portable tools in .tools/

$ErrorActionPreference = "Stop"
$ProjectRoot = $PSScriptRoot

# Use portable tools if system git/gh not available
$git = Get-Command git -ErrorAction SilentlyContinue
$gh = Get-Command gh -ErrorAction SilentlyContinue
if (-not $git) { $env:PATH = "$ProjectRoot\.tools\git\cmd;$env:PATH" }
if (-not $gh) { $env:PATH = "$ProjectRoot\.tools\bin;$env:PATH" }

Set-Location $ProjectRoot

Write-Host "Checking GitHub authentication..."
gh auth status
if ($LASTEXITCODE -ne 0) {
    Write-Host "Login required. A browser window will open."
    gh auth login --hostname github.com --git-protocol https --web
}

$repoName = "argentina-fx-intelligence"
Write-Host "Creating public repository: $repoName"
gh repo create $repoName `
    --public `
    --source . `
    --remote origin `
    --push `
    --description "Autonomous EUR/ARS exchange decision engine for Europeans living in Argentina"

Write-Host ""
Write-Host "Done! Repository URL:"
gh repo view --web 2>$null
gh repo view --json url -q .url
