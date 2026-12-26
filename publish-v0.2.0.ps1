# Run from the repository root in Windows PowerShell. Requires git and gh authentication.
$ErrorActionPreference = 'Stop'
$repo = 'pir8g33k/ubuntu-syslog-teams-monitor'
$tag = 'v0.2.0'
if (-not (Test-Path '.git')) { throw 'Run from your Git repository root.' }
& gh auth status
if ($LASTEXITCODE -ne 0) { throw 'Authenticate GitHub CLI first.' }
& git switch main
if ($LASTEXITCODE -ne 0) { throw 'Could not switch to main.' }
& git pull --ff-only origin main
if ($LASTEXITCODE -ne 0) { throw 'Could not fast-forward main.' }
if ((& git status --porcelain)) { throw 'Working tree not clean. Commit or resolve changes first.' }
& git fetch origin --tags
if ($LASTEXITCODE -ne 0) { throw 'Could not fetch tags.' }
& python -m py_compile src/monitor.py src/source_health.py
if ($LASTEXITCODE -ne 0) { throw 'Python syntax failed.' }
& python -m json.tool config/config.example.json | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'JSON invalid.' }
# Ubuntu-only unit tests are expected to run in GitHub Actions, not native Windows.
Write-Host 'Review GitHub Actions on main, feature parity, and live Ubuntu/Teams tests before continuing.'
$confirmation = Read-Host 'Type RELEASE to publish a prerelease (anything else aborts)'
if ($confirmation -cne 'RELEASE') { throw 'Release cancelled.' }
$existingTag = & git tag -l $tag
if ($existingTag) { throw "Tag $tag already exists. Inspect it instead of rewriting it." }
& gh release view $tag --repo $repo 2>$null
if ($LASTEXITCODE -eq 0) { throw "Release $tag already exists." }
& git tag -a $tag -m 'v0.2.0 - Consolidated Syslog Teams Monitor candidate'
if ($LASTEXITCODE -ne 0) { throw 'Tag creation failed.' }
& git push origin $tag
if ($LASTEXITCODE -ne 0) { throw 'Tag push failed.' }
& gh release create $tag --repo $repo --title 'v0.2.0 - Consolidated Syslog Teams Monitor (Prerelease)' --notes-file 'release/RELEASE_NOTES_v0.2.0.md' --prerelease
if ($LASTEXITCODE -ne 0) { throw 'GitHub release failed.' }
& gh release view $tag --repo $repo
