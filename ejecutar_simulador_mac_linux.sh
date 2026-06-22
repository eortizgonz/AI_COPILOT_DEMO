#!/bin/sh
export MII_ENABLED=true
export MII_BASE_URL="http://127.0.0.1:5000/XMII"
export MII_USER="demo"
export MII_PASSWORD="demo"
export MII_VERIFY_SSL=false
export MII_PRODUCTION_QUERY="/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json"
export MII_TICKETS_QUERY="/Illuminator?QueryTemplate=ManufacturingAI/Tickets/GetOpenTickets&Content-Type=text/json"
export APP_HOST="0.0.0.0"
export APP_PORT="5000"
python3 app.py
