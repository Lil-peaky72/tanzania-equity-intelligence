# Clone TEI reference projects into a sibling folder, not inside the TEI application.
# Run from any PowerShell directory. Requires Git for Windows.
$ErrorActionPreference = "Stop"

$parent = Split-Path -Parent (Get-Location)
$target = Join-Path $parent "tei-reference-lab"

New-Item -ItemType Directory -Force -Path $target | Out-Null

function Clone-Reference {
    param(
        [Parameter(Mandatory=$true)][string]$Name,
        [Parameter(Mandatory=$true)][string]$Url,
        [string[]]$SparsePaths = @()
    )

    $destination = Join-Path $target $Name

    if (Test-Path (Join-Path $destination ".git")) {
        Write-Host "Already cloned: $Name"
        git -C $destination fetch --depth 1 origin
        git -C $destination pull --ff-only
        return
    }

    if (Test-Path $destination) {
        throw "Destination exists but is not a Git repository: $destination"
    }

    if ($SparsePaths.Count -gt 0) {
        git clone --depth 1 --filter=blob:none --sparse $Url $destination
        if ($LASTEXITCODE -ne 0) { throw "Clone failed: $Name" }
        git -C $destination sparse-checkout set @SparsePaths
    } else {
        git clone --depth 1 $Url $destination
    }

    if ($LASTEXITCODE -ne 0) { throw "Clone failed: $Name" }
}

# ReUI is a large component catalogue. Sparse checkout keeps the useful
# source/registry areas without pulling the entire showcase site.
Clone-Reference -Name "reui" -Url "https://github.com/keenthemes/reui.git" -SparsePaths @(
    "registry-reui",
    "packages/registry",
    "README.md",
    "LICENSE.md",
    "package.json"
)

Clone-Reference -Name "OpenTerminal" -Url "https://github.com/ErTasselli/OpenTerminal.git"
Clone-Reference -Name "portfolio-analytics" -Url "https://github.com/EAlmazanG/portfolio-analytics.git"

Write-Host "`nReference repositories are available at: $target"
foreach ($name in @("reui", "OpenTerminal", "portfolio-analytics")) {
    $path = Join-Path $target $name
    if (Test-Path (Join-Path $path ".git")) {
        $sha = git -C $path rev-parse --short HEAD
        $origin = git -C $path remote get-url origin
        Write-Host "$name | $sha | $origin"
    }
}
