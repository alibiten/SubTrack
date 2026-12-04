$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot/..
if (!(Test-Path .venv/Scripts/python.exe)) { throw 'Create the project virtual environment first. See README.md.' }
& .venv/Scripts/python.exe -m streamlit run app/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
exit $LASTEXITCODE
