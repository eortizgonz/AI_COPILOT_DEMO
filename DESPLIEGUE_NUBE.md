# Despliegue en la nube - Manufacturing AI Copilot Demo MII/ME Simulator

Esta version esta lista para correr en nube usando el simulador SAP MII y SAP ME local dentro de la misma aplicacion.

## Que significa "MII local y ME local" en nube

La app publica una unica URL, por ejemplo:

```text
https://manufacturing-ai-copilot-demo.onrender.com
```

Dentro de esa misma URL existen los endpoints simulados:

```text
/XMII/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json
/ME/api/production-orders
/ME/api/sfc-status
/ME/api/nonconformances
```

El copiloto consulta internamente `http://127.0.0.1:$PORT/XMII`, por eso no necesita SAP real.

## Opcion recomendada: Render

1. Crea una cuenta en Render.
2. Crea un repositorio GitHub y sube esta carpeta completa.
3. En Render selecciona **New > Web Service**.
4. Conecta el repositorio.
5. Usa esta configuracion:

```text
Runtime: Python
Build Command: pip install -r requirements.txt
Start Command: python app.py
Health Check Path: /health
```

6. Agrega estas variables de entorno:

```text
APP_HOST=0.0.0.0
MII_ENABLED=true
MII_USER=demo
MII_PASSWORD=demo
MII_VERIFY_SSL=false
```

7. Deploy.

Cuando termine, abre la URL publica de Render.

## Opcion Railway

1. Crea un proyecto en Railway.
2. Conecta el repositorio GitHub o sube esta carpeta.
3. Railway detectara `railway.json`.
4. Variables sugeridas:

```text
APP_HOST=0.0.0.0
MII_ENABLED=true
MII_USER=demo
MII_PASSWORD=demo
MII_VERIFY_SSL=false
```

5. Deploy.

## Opcion Docker

Construir imagen:

```bash
docker build -t manufacturing-ai-copilot-demo .
```

Ejecutar local como contenedor:

```bash
docker run -p 5000:5000 -e PORT=5000 manufacturing-ai-copilot-demo
```

Abrir:

```text
http://127.0.0.1:5000
```

## Verificacion despues del deploy

Abre estos endpoints en el navegador:

```text
/health
/cloud/info
/simulator/status
/XMII
/XMII/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json
/ME/api/production-orders
```

## Preguntas para probar el copiloto

- ¿Que linea tuvo menor rendimiento?
- ¿Cual fue la principal causa de parada?
- ¿Donde hubo mas scrap?
- Resumir turno A
- Sugerir acciones correctivas
- Generar reporte diario
- Resumen SAP ME
- Ayudar a resolver ticket TCK-1001

## Pasar despues a SAP MII real

Cuando quieras conectar SAP MII real, cambia las variables:

```text
MII_BASE_URL=https://tu-servidor-mii:puerto/XMII
MII_USER=usuario_real
MII_PASSWORD=password_real
MII_VERIFY_SSL=true
MII_PRODUCTION_QUERY=/Illuminator?QueryTemplate=Ruta/Real/GetProduction&Content-Type=text/json
MII_TICKETS_QUERY=/Illuminator?QueryTemplate=Ruta/Real/GetTickets&Content-Type=text/json
```

Si `MII_BASE_URL` no se define, la app usa el simulador local automaticamente.
