@echo off
set MII_ENABLED=true
set MII_BASE_URL=http://127.0.0.1:5000/XMII
set MII_USER=demo
set MII_PASSWORD=demo
set MII_VERIFY_SSL=false
set MII_PRODUCTION_QUERY=/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction^&Content-Type=text/json
set MII_TICKETS_QUERY=/Illuminator?QueryTemplate=ManufacturingAI/Tickets/GetOpenTickets^&Content-Type=text/json
set APP_HOST=0.0.0.0
set APP_PORT=5000
python app.py
pause
