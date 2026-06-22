from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import csv, json, re, os, sys, socket
from pathlib import Path
from datetime import datetime
from mii_client import MIIClient

BASE = Path(__file__).parent
DATA_FILE = BASE / 'data' / 'production_data.csv'
TICKETS_FILE = BASE / 'data' / 'tickets.csv'
ME_ORDERS_FILE = BASE / 'data' / 'me_orders.csv'
ME_SFC_FILE = BASE / 'data' / 'me_sfc_status.csv'
ME_NC_FILE = BASE / 'data' / 'me_nonconformances.csv'
DOCS_DIR = BASE / 'docs'
REPORT_FILE = BASE / 'data' / 'daily_report.md'


def configure_default_local_simulators():
    """Configura MII local por defecto para nube y demo.

    En Render/Railway/Docker el simulador vive dentro de la misma app, por eso
    se usa 127.0.0.1 y el puerto asignado por la nube. Si luego quieres usar
    SAP MII real, define MII_BASE_URL, MII_USER y MII_PASSWORD en el servicio.
    """
    port = os.getenv('PORT') or os.getenv('APP_PORT') or '5000'
    os.environ.setdefault('MII_ENABLED', 'true')
    os.environ.setdefault('MII_BASE_URL', f'http://127.0.0.1:{port}/XMII')
    os.environ.setdefault('MII_USER', 'demo')
    os.environ.setdefault('MII_PASSWORD', 'demo')
    os.environ.setdefault('MII_VERIFY_SSL', 'false')
    os.environ.setdefault('MII_PRODUCTION_QUERY', '/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json')
    os.environ.setdefault('MII_TICKETS_QUERY', '/Illuminator?QueryTemplate=ManufacturingAI/Tickets/GetOpenTickets&Content-Type=text/json')


configure_default_local_simulators()
MII = MIIClient()
LAST_DATA_SOURCE = 'CSV_SIMULADO'


def load_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k, v in list(r.items()):
            if k in {'planned_units','actual_units','runtime_min','downtime_min','scrap_units','planned_qty','completed_qty','scrap_qty','quantity'}:
                try:
                    r[k] = int(float(v))
                except Exception:
                    pass
            elif k == 'oee':
                try:
                    r[k] = float(v)
                except Exception:
                    pass
        if 'planned_units' in r and 'actual_units' in r and r.get('planned_units'):
            r['performance'] = r['actual_units'] / r['planned_units']
    return rows


def group_sum(rows, key, value):
    out = {}
    for r in rows:
        out[r[key]] = out.get(r[key], 0) + r[value]
    return out


def get_production_rows():
    """Obtiene datos desde SAP MII si esta configurado; si falla, vuelve a CSV simulado."""
    global LAST_DATA_SOURCE
    if MII.configured():
        try:
            rows, source = MII.get_production_rows()
            if rows:
                LAST_DATA_SOURCE = source
                for r in rows:
                    if 'performance' not in r and r.get('planned_units'):
                        r['performance'] = r['actual_units'] / r['planned_units']
                return rows
        except Exception as exc:
            LAST_DATA_SOURCE = f"CSV_SIMULADO fallback por error MII: {exc}"
    LAST_DATA_SOURCE = 'CSV_SIMULADO'
    return load_csv(DATA_FILE)


def get_ticket_rows():
    if MII.configured():
        try:
            rows, _ = MII.get_ticket_rows()
            if rows:
                return rows
        except Exception:
            pass
    return load_csv(TICKETS_FILE)


def get_me_orders():
    return load_csv(ME_ORDERS_FILE)


def get_me_sfc():
    return load_csv(ME_SFC_FILE)


def get_me_nonconformances():
    return load_csv(ME_NC_FILE)


def lower_performance(rows):
    row = sorted(rows, key=lambda r: r['performance'])[0]
    return f"La linea con menor rendimiento fue {row['line']} en turno {row['shift']}, con {row['performance']:.1%} de cumplimiento ({row['actual_units']}/{row['planned_units']} unidades) y OEE {row['oee']:.0%}."


def main_stop_cause(rows):
    agg = group_sum(rows, 'main_stop_cause', 'downtime_min')
    cause, mins = sorted(agg.items(), key=lambda x: x[1], reverse=True)[0]
    return f"La principal causa de parada fue '{cause}', acumulando {mins} minutos de downtime."


def most_scrap(rows):
    row = sorted(rows, key=lambda r: r['scrap_units'], reverse=True)[0]
    return f"El mayor scrap se produjo en {row['line']}, turno {row['shift']}: {row['scrap_units']} unidades. Causa principal: {row['scrap_cause']}."


def shift_summary(rows, shift=None):
    scope = [r for r in rows if not shift or r['shift'].upper() == shift.upper()]
    if not scope:
        return f"No hay datos para el turno {shift}."
    planned = sum(r['planned_units'] for r in scope)
    actual = sum(r['actual_units'] for r in scope)
    scrap = sum(r['scrap_units'] for r in scope)
    downtime = sum(r['downtime_min'] for r in scope)
    avg_oee = sum(r['oee'] for r in scope) / len(scope)
    worst = sorted(scope, key=lambda r: r['performance'])[0]
    stop_agg = group_sum(scope, 'main_stop_cause', 'downtime_min')
    top_stop = sorted(stop_agg.items(), key=lambda x: x[1], reverse=True)[0][0]
    label = f"turno {shift.upper()}" if shift else 'periodo seleccionado'
    return (f"Resumen del {label}: produccion {actual}/{planned} unidades ({actual/planned:.1%}), "
            f"scrap total {scrap} unidades, downtime {downtime} min y OEE promedio {avg_oee:.0%}. "
            f"Mayor oportunidad: {worst['line']} por bajo rendimiento. Causa de parada dominante: {top_stop}.")


def corrective_actions(rows):
    worst_scrap = sorted(rows, key=lambda r: r['scrap_units'], reverse=True)[0]
    worst_perf = sorted(rows, key=lambda r: r['performance'])[0]
    top_stop = sorted(group_sum(rows, 'main_stop_cause', 'downtime_min').items(), key=lambda x: x[1], reverse=True)[0][0]
    return '\n'.join([
        f"1. Priorizar {worst_perf['line']}: revisar causa '{worst_perf['main_stop_cause']}' y ejecutar contencion de mantenimiento antes del siguiente turno.",
        f"2. Reducir scrap en {worst_scrap['line']}: atacar '{worst_scrap['scrap_cause']}', validar parametros de proceso y bloquear producto no conforme.",
        f"3. Hacer analisis 5 Porques sobre '{top_stop}' y registrar responsable, accion, fecha compromiso y verificacion de efectividad."
    ])


def search_docs(question):
    q = question.lower()
    docs = {
        'SOP_L2_Mezcla.pdf': 'Para temperatura fuera de rango en L2: revisar sensor PT-204, valvula de vapor y calibracion. Para humedad fuera de especificacion: revisar materia prima y tiempo de mezcla.',
        'SOP_L3_Llenado.pdf': 'Para sobrellenado o falla de bomba dosificadora en L3: revisar filtro, sello mecanico, caudal, boquillas y recalibrar volumen con prueba de 30 muestras.',
        'Guia_Tickets_Mantenimiento.pdf': 'Flujo de ticket: registrar sintoma, linea, hora, evidencia, variable de proceso, contencion, causa probable, responsable y fecha compromiso.'
    }
    tokens = [t for t in re.findall(r'\w+', q) if t not in {'sop','consultar','documentacion','documento','procedimiento','manual'}]
    scored = []
    for filename, snippet in docs.items():
        blob = (filename + ' ' + snippet).lower().replace('_', ' ')
        score = sum(1 for t in tokens if t in blob)
        if score:
            scored.append((score, filename, snippet))
    scored.sort(reverse=True)
    return '\n'.join([f"- {filename}: {snippet}" for _, filename, snippet in scored[:3]]) if scored else 'No encontre una coincidencia directa en la documentacion. Prueba con: L2 mezcla, L3 llenado, tickets, temperatura, bomba o sobrellenado.'


def ticket_help(question):
    tickets = get_ticket_rows()
    q = question.lower()
    id_match = re.search(r'tck-?\d+', q)
    if id_match:
        normalized = id_match.group(0).replace('tck', 'TCK').replace('TCK', 'TCK-') if '-' not in id_match.group(0) else id_match.group(0).upper()
        matched = [r for r in tickets if r['ticket_id'].upper() == normalized.upper()]
    else:
        q_tokens = {t for t in re.findall(r'\w+', q) if t not in {'ticket','resolver','ayudar','mantenimiento'}}
        matched = []
        for r in tickets:
            blob = ' '.join(str(v).lower() for v in r.values())
            if any(t in blob for t in q_tokens):
                matched.append(r)
    if not matched:
        matched = tickets
    return '\n'.join([f"{r['ticket_id']} ({r['priority']}) - {r['line']}: {r['symptom']}. Accion sugerida: {r['suggested_action']}" for r in matched[:3]])


def me_summary():
    orders = get_me_orders()
    sfcs = get_me_sfc()
    ncs = get_me_nonconformances()
    active_orders = [o for o in orders if o['status'] in {'IN_PROCESS','RELEASED'}]
    holds = [s for s in sfcs if s['status'] == 'HOLD']
    open_ncs = [n for n in ncs if n['status'] == 'OPEN']
    return (f"SAP ME simulado: {len(active_orders)} ordenes activas/liberadas, {len(sfcs)} SFC monitoreados, "
            f"{len(holds)} SFC en hold y {len(open_ncs)} no conformidades abiertas. "
            f"Mayor foco ME: {open_ncs[0]['line']} por {open_ncs[0]['defect']} si no se corrige.")


def daily_report(rows):
    planned = sum(r['planned_units'] for r in rows)
    actual = sum(r['actual_units'] for r in rows)
    content = f"""# Reporte diario de produccion - Demo
Fecha de generacion: {datetime.now().strftime('%Y-%m-%d %H:%M')}
Fuente de datos: {LAST_DATA_SOURCE}

## Indicadores
- Produccion total: {actual}/{planned} unidades ({actual/planned:.1%})
- OEE promedio: {sum(r['oee'] for r in rows)/len(rows):.0%}
- Downtime total: {sum(r['downtime_min'] for r in rows)} minutos
- Scrap total: {sum(r['scrap_units'] for r in rows)} unidades

## Hallazgos del copiloto
- {lower_performance(rows)}
- {main_stop_cause(rows)}
- {most_scrap(rows)}
- {me_summary()}

## Acciones correctivas sugeridas
{corrective_actions(rows)}
"""
    REPORT_FILE.write_text(content, encoding='utf-8')
    return content


def answer(question):
    rows = get_production_rows()
    q = question.lower()
    if 'sap me' in q or 'me ' in q or 'sfc' in q or 'orden' in q or 'no conformidad' in q or 'nonconformance' in q:
        return me_summary()
    if 'menor rendimiento' in q or 'bajo rendimiento' in q or 'peor rendimiento' in q:
        return lower_performance(rows)
    if 'principal causa' in q or 'causa de parada' in q or 'parada' in q:
        return main_stop_cause(rows)
    if 'scrap' in q or 'merma' in q or 'rechazo' in q:
        return most_scrap(rows)
    if 'resum' in q and 'turno' in q:
        shift = 'A' if 'turno a' in q or q.strip().endswith('a') else ('B' if 'turno b' in q or q.strip().endswith('b') else None)
        return shift_summary(rows, shift)
    if 'accion' in q or 'correctiva' in q or 'suger' in q:
        return corrective_actions(rows)
    if 'reporte' in q or 'diario' in q:
        return daily_report(rows)
    if 'ticket' in q or 'resolver' in q or 'mantenimiento' in q:
        return ticket_help(question)
    if 'document' in q or 'sop' in q or 'procedimiento' in q or 'manual' in q or 'temperatura' in q or 'bomba' in q:
        return search_docs(question)
    return 'Puedo responder sobre menor rendimiento, causa de parada, scrap, resumen de turno, acciones correctivas, reporte diario, documentacion tecnica, tickets y datos simulados de SAP ME.'


def to_rowsets_xml(rows):
    cols = sorted(rows[0].keys()) if rows else []
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', '<Rowsets><Rowset>']
    for row in rows:
        parts.append('<Row>')
        for col in cols:
            value = str(row.get(col, '')).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
            parts.append(f'<{col}>{value}</{col}>')
        parts.append('</Row>')
    parts.append('</Rowset></Rowsets>')
    return ''.join(parts)


def mii_simulator_response(query):
    template = (query.get('QueryTemplate') or [''])[0]
    content_type = (query.get('Content-Type') or query.get('Content-type') or ['text/json'])[0]
    if 'Tickets' in template or 'Ticket' in template:
        rows = load_csv(TICKETS_FILE)
    else:
        rows = load_csv(DATA_FILE)
    if 'xml' in content_type.lower():
        return to_rowsets_xml(rows), 'application/xml; charset=utf-8'
    return json.dumps({'Rowsets': {'Rowset': [{'Row': rows}]}, 'source': 'SAP_MII_SIMULATOR'}, ensure_ascii=False), 'application/json; charset=utf-8'


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        return s.getsockname()[0]
    except Exception:
        return '127.0.0.1'
    finally:
        s.close()


class Handler(BaseHTTPRequestHandler):
    def send_text(self, text, content_type='text/plain; charset=utf-8', status=200):
        data = text.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, obj, status=200):
        self.send_text(json.dumps(obj, ensure_ascii=False), 'application/json; charset=utf-8', status)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)
        if path == '/':
            html = (BASE / 'templates' / 'index.html').read_text(encoding='utf-8')
            metrics_rows = get_production_rows()
            planned = sum(r['planned_units'] for r in metrics_rows)
            actual = sum(r['actual_units'] for r in metrics_rows)
            me_orders = get_me_orders()
            me_sfc = get_me_sfc()
            me_nc = get_me_nonconformances()
            metrics = {
                'production': actual,
                'planned': planned,
                'oee': f"{sum(r['oee'] for r in metrics_rows)/len(metrics_rows):.0%}",
                'downtime': sum(r['downtime_min'] for r in metrics_rows),
                'scrap': sum(r['scrap_units'] for r in metrics_rows),
                'me_orders': len(me_orders),
                'me_holds': len([s for s in me_sfc if s['status'] == 'HOLD']),
                'me_nc': len([n for n in me_nc if n['status'] == 'OPEN']),
                'rows_json': json.dumps(metrics_rows, ensure_ascii=False),
                'orders_json': json.dumps(me_orders, ensure_ascii=False),
                'sfc_json': json.dumps(me_sfc, ensure_ascii=False),
                'nc_json': json.dumps(me_nc, ensure_ascii=False),
                'data_source': LAST_DATA_SOURCE,
                'cloud_url': os.getenv('PUBLIC_URL', os.getenv('RENDER_EXTERNAL_URL', '')),
                'app_port': os.getenv('PORT') or os.getenv('APP_PORT') or '5000'
            }
            for k, v in metrics.items():
                html = html.replace('{{ ' + k + ' }}', str(v))
            self.send_text(html, 'text/html; charset=utf-8')
        elif path == '/static/styles.css':
            self.send_text((BASE / 'static' / 'styles.css').read_text(encoding='utf-8'), 'text/css; charset=utf-8')
        elif path == '/static/app.js':
            self.send_text((BASE / 'static' / 'app.js').read_text(encoding='utf-8'), 'application/javascript; charset=utf-8')
        elif path == '/health':
            self.send_json({'status': 'ok', 'app': 'Manufacturing AI Copilot Demo', 'simulators': {'mii': 'ONLINE', 'me': 'ONLINE'}})
        elif path == '/cloud/info':
            self.send_json({'runtime': 'cloud-ready', 'port': os.getenv('PORT') or os.getenv('APP_PORT') or '5000', 'mii_base_url': os.getenv('MII_BASE_URL'), 'local_simulators': True})
        elif path == '/mii/status':
            self.send_json(MII.status())
        elif path in ('/XMII', '/XMII/'):
            self.send_json({'system': 'SAP_MII_SIMULATOR', 'status': 'ONLINE', 'message': 'XMII simulator root active'})
        elif path == '/simulator/status':
            self.send_json({'mii': 'ONLINE', 'me': 'ONLINE', 'message': 'Simuladores locales SAP MII y SAP ME activos dentro de esta demo.'})
        elif path == '/simulator/mii/production':
            self.send_json({'system': 'SAP_MII_SIMULATOR', 'rows': load_csv(DATA_FILE)})
        elif path == '/simulator/mii/tickets':
            self.send_json({'system': 'SAP_MII_SIMULATOR', 'rows': load_csv(TICKETS_FILE)})
        elif path == '/simulator/me/orders':
            self.send_json({'system': 'SAP_ME_SIMULATOR', 'rows': get_me_orders()})
        elif path == '/simulator/me/sfc':
            self.send_json({'system': 'SAP_ME_SIMULATOR', 'rows': get_me_sfc()})
        elif path == '/simulator/me/nonconformances':
            self.send_json({'system': 'SAP_ME_SIMULATOR', 'rows': get_me_nonconformances()})
        elif path == '/XMII/Illuminator' or path.endswith('/Illuminator'):
            text, ctype = mii_simulator_response(query)
            self.send_text(text, ctype)
        elif path == '/ME/api/production-orders':
            self.send_json({'orders': get_me_orders()})
        elif path == '/ME/api/sfc-status':
            self.send_json({'sfcs': get_me_sfc()})
        elif path == '/ME/api/nonconformances':
            self.send_json({'nonconformances': get_me_nonconformances()})
        elif path == '/report':
            text = daily_report(get_production_rows())
            data = text.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/markdown; charset=utf-8')
            self.send_header('Content-Disposition', 'attachment; filename="reporte_diario_demo.md"')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_text('Not found', status=404)

    def do_POST(self):
        if urlparse(self.path).path != '/ask':
            self.send_text('Not found', status=404); return
        length = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(length).decode('utf-8')
        payload = json.loads(body or '{}')
        self.send_json({'answer': answer(payload.get('question', ''))})


def main():
    host = os.getenv('APP_HOST', '0.0.0.0')
    port = int(os.getenv('PORT') or os.getenv('APP_PORT') or '5000')
    if '--host=127.0.0.1' in sys.argv:
        host = '127.0.0.1'
    print('Manufacturing AI Copilot Demo + Simulador MII/ME')
    print(f'En este computador: http://127.0.0.1:{port}')
    print(f'En celular misma WiFi: http://{local_ip()}:{port}')
    print(f'Endpoint MII simulado: http://127.0.0.1:{port}/XMII/Illuminator?QueryTemplate=ManufacturingAI/Production/GetProduction&Content-Type=text/json')
    print(f'Endpoint ME simulado: http://127.0.0.1:{port}/ME/api/production-orders')
    if os.getenv('PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL'):
        print('URL publica nube:', os.getenv('PUBLIC_URL') or os.getenv('RENDER_EXTERNAL_URL'))
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == '__main__':
    main()
