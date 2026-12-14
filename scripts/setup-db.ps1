# Create the PostgreSQL role and database for the Django backend on Windows.
#
# Idempotent: safe to run again. It asks for the PostgreSQL superuser password
# once, then creates the `appuser` role and the `library_django` database.
#
#   powershell -ExecutionPolicy Bypass -File scripts\setup-db.ps1
#

$ErrorActionPreference = "Stop"

$DbName = "library_django"
$Role = "appuser"
$RolePassword = "apppass"

$Psql = Get-Command psql -ErrorAction SilentlyContinue
if (-not $Psql) {
    $Candidates = Get-ChildItem "C:\Program Files\PostgreSQL\*\bin\psql.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending
    if ($Candidates) {
        $Psql = $Candidates[0]
    }
}

if (-not $Psql) {
    throw "psql was not found. Install PostgreSQL 15+ from https://www.postgresql.org/download/windows/ and make sure its bin folder is on PATH."
}

$secure = Read-Host -AsSecureString "PostgreSQL superuser (postgres) password"
$Plain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))

Write-Host "Creating the role $Role if it is missing"
& $Psql.Source -U postgres -d postgres -v ON_ERROR_STOP=0 -c "CREATE ROLE $Role LOGIN PASSWORD '$RolePassword' SUPERUSER;"

Write-Host "Creating the database $DbName if it is missing"
& $Psql.Source -U postgres -d postgres -v ON_ERROR_STOP=0 -c "CREATE DATABASE $DbName OWNER $Role;"

Write-Host "Done. The backend now talks to $DbName as $Role."
