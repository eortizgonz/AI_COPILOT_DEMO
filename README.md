# Manufacturing AI Copilot Demo + Simulador SAP MII / SAP ME

Demo local para visualizar un Manufacturing AI Copilot con datos simulados de produccion, SAP MII y SAP ME.

No necesita SAP real. Incluye:

- Copiloto web responsive para computador y celular.
- Simulador SAP MII con endpoint estilo `/XMII/Illuminator`.
- Simulador SAP ME con endpoints REST de ordenes, SFC y no conformidades.
- Datos CSV simulados.
- Documentacion PDF de procesos.
- Tickets de mantenimiento simulados.
- Reporte diario descargable.

## Ejecutar rapido en Windows

1. Descomprimir el ZIP.
2. Entrar a la carpeta `Manufacturing_AI_Copilot_Demo`.
3. Doble clic en:

```text
ejecutar_simulador_windows.bat
```

La terminal mostrara:

```text
En este computador: http://127.0.0.1:5000
En celular misma WiFi: http://TU-IP:5000
```

Abre la URL en el navegador.

## Ejecutar rapido en Mac / Linux

```bash
cd Manufacturing_AI_Copilot_Demo
chmod +x ejecutar_simulador_mac_linux.sh
./ejecutar_simulador_mac_linux.sh
```

## Ver en celular

El computador y el celular deben estar en la misma red WiFi. Usa la direccion que imprime la terminal, por ejemplo:

```text
http://192.168.1.25:5000
```

Si Windows Firewall pregunta, permite acceso en redes privadas.

## Endpoints simulados SAP MII

Produccion estilo QueryTemplate:

```text
http://127.0.0.1:5000/XMII/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json
```

Tickets estilo QueryTemplate:

```text
http://127.0.0.1:5000/XMII/Illuminator?QueryTemplate=ManufacturingAI/Tickets/GetOpenTickets&Content-Type=text/json
```

Tambien hay endpoints JSON directos:

```text
http://127.0.0.1:5000/simulator/mii/production
http://127.0.0.1:5000/simulator/mii/tickets
```

## Endpoints simulados SAP ME

```text
http://127.0.0.1:5000/ME/api/production-orders
http://127.0.0.1:5000/ME/api/sfc-status
http://127.0.0.1:5000/ME/api/nonconformances
```

Y tambien:

```text
http://127.0.0.1:5000/simulator/me/orders
http://127.0.0.1:5000/simulator/me/sfc
http://127.0.0.1:5000/simulator/me/nonconformances
```

## Preguntas de ejemplo para el copiloto

- ¿Que linea tuvo menor rendimiento?
- ¿Cual fue la principal causa de parada?
- ¿Donde hubo mas scrap?
- Resumir turno A
- Sugerir acciones correctivas
- Generar reporte diario
- Consultar SOP L3 bomba dosificadora
- Ayudar a resolver ticket TCK-1001
- Resumen SAP ME

## Como funciona el simulador

El script de ejecucion configura estas variables:

```text
MII_ENABLED=true
MII_BASE_URL=http://127.0.0.1:5000/XMII
MII_USER=demo
MII_PASSWORD=demo
```

Asi el copiloto consulta su propio endpoint MII local, como si fuera SAP MII. Se usa `ThreadingHTTPServer` para permitir llamadas internas sin bloquear la app.

Para conectar con un SAP MII real en el futuro, cambia `MII_BASE_URL`, usuario, password y QueryTemplates en las variables de entorno.

---

# Version lista para nube

Esta version tambien puede publicarse en nube manteniendo los simuladores SAP MII y SAP ME dentro de la misma app.

Archivos agregados para despliegue:

```text
Dockerfile
Procfile
render.yaml
railway.json
.env.cloud.example
DESPLIEGUE_NUBE.md
```

La app usa automaticamente el puerto definido por la plataforma cloud con la variable `PORT`.

## URLs utiles en nube

```text
/health
/cloud/info
/simulator/status
/XMII
/XMII/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json
/ME/api/production-orders
```

Para instrucciones completas revisa:

```text
DESPLIEGUE_NUBE.md
```
