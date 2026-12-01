# One command to build the operator form and start everything.
# Run from this folder:  .\run.ps1
$root = $PSScriptRoot

Set-Location "$root\frontend"
npm install
npm run build

Set-Location $root
& ".\venv\Scripts\Activate.ps1"
python manage.py migrate
python manage.py runserver
