@echo off
cd /d "C:\Users\muham\OneDrive\Documents\GSoC-2026\Organization-and-Projects-List-2026"

:: Activate the virtual environment
call .venv\Scripts\activate.bat

:: Run the scraper in headless mode
python scraper.py --headless

:: Send the CSV file via email
python email_sender.py

:: Deactivate (optional, but good practice)
deactivate
