import csv
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet

base = Path('/mnt/data/Manufacturing_AI_Copilot_Demo')
data = base/'data'
docs = base/'docs'

rows = [
    {'date':'2026-06-17','shift':'A','line':'L1 Empaque','planned_units':5200,'actual_units':4940,'runtime_min':420,'downtime_min':55,'main_stop_cause':'Cambio de formato','scrap_units':110,'scrap_cause':'Sello defectuoso','oee':0.82},
    {'date':'2026-06-17','shift':'A','line':'L2 Mezcla','planned_units':4800,'actual_units':4320,'runtime_min':390,'downtime_min':88,'main_stop_cause':'Falla sensor temperatura','scrap_units':145,'scrap_cause':'Humedad fuera de especificacion','oee':0.74},
    {'date':'2026-06-17','shift':'A','line':'L3 Llenado','planned_units':6100,'actual_units':5850,'runtime_min':430,'downtime_min':36,'main_stop_cause':'Microparadas por boquilla','scrap_units':96,'scrap_cause':'Sobrellenado','oee':0.86},
    {'date':'2026-06-17','shift':'B','line':'L1 Empaque','planned_units':5400,'actual_units':4990,'runtime_min':405,'downtime_min':72,'main_stop_cause':'Atasco de carton','scrap_units':132,'scrap_cause':'Etiqueta mal posicionada','oee':0.79},
    {'date':'2026-06-17','shift':'B','line':'L2 Mezcla','planned_units':5000,'actual_units':4550,'runtime_min':402,'downtime_min':64,'main_stop_cause':'Limpieza no planificada','scrap_units':118,'scrap_cause':'Variacion de viscosidad','oee':0.78},
    {'date':'2026-06-17','shift':'B','line':'L3 Llenado','planned_units':6200,'actual_units':5700,'runtime_min':410,'downtime_min':81,'main_stop_cause':'Falla bomba dosificadora','scrap_units':210,'scrap_cause':'Sobrellenado','oee':0.73},
    {'date':'2026-06-16','shift':'A','line':'L1 Empaque','planned_units':5200,'actual_units':5060,'runtime_min':430,'downtime_min':42,'main_stop_cause':'Atasco de carton','scrap_units':105,'scrap_cause':'Etiqueta mal posicionada','oee':0.85},
    {'date':'2026-06-16','shift':'A','line':'L2 Mezcla','planned_units':4800,'actual_units':4680,'runtime_min':435,'downtime_min':28,'main_stop_cause':'Ajuste de receta','scrap_units':76,'scrap_cause':'Humedad fuera de especificacion','oee':0.88},
    {'date':'2026-06-16','shift':'A','line':'L3 Llenado','planned_units':6100,'actual_units':5930,'runtime_min':440,'downtime_min':25,'main_stop_cause':'Microparadas por boquilla','scrap_units':87,'scrap_cause':'Sobrellenado','oee':0.89},
]
with open(data/'production_data.csv','w',newline='',encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
    writer.writeheader(); writer.writerows(rows)

tickets = [
    {'ticket_id':'TCK-1001','line':'L2 Mezcla','priority':'Alta','symptom':'Temperatura inestable en tanque M2','status':'Abierto','suggested_action':'Verificar sensor PT-204, calibracion y conexion del PLC.'},
    {'ticket_id':'TCK-1002','line':'L3 Llenado','priority':'Alta','symptom':'Bomba dosificadora pierde caudal','status':'Abierto','suggested_action':'Revisar filtro, sello mecanico y curva de caudal.'},
    {'ticket_id':'TCK-1003','line':'L1 Empaque','priority':'Media','symptom':'Atascos recurrentes de carton','status':'En progreso','suggested_action':'Ajustar guias laterales, presion de alimentador y revisar lote de carton.'},
]
with open(data/'tickets.csv','w',newline='',encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=tickets[0].keys())
    writer.writeheader(); writer.writerows(tickets)

styles = getSampleStyleSheet()
def make_pdf(filename, title, sections, table_data=None):
    path = docs/filename
    doc = SimpleDocTemplate(str(path), pagesize=letter, rightMargin=48, leftMargin=48, topMargin=48, bottomMargin=48)
    story = [Paragraph(title, styles['Title']), Spacer(1, 12)]
    for heading, body in sections:
        story.append(Paragraph(heading, styles['Heading2']))
        for p in body:
            story.append(Paragraph(p, styles['BodyText']))
            story.append(Spacer(1, 6))
    if table_data:
        t = Table(table_data, hAlign='LEFT')
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0), colors.lightgrey),
            ('GRID',(0,0),(-1,-1),0.5, colors.grey),
            ('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
            ('VALIGN',(0,0),(-1,-1),'TOP'),
        ]))
        story.append(t)
    doc.build(story)

make_pdf('SOP_L2_Mezcla.pdf','SOP Linea L2 Mezcla',[
    ('Objetivo',['Asegurar mezcla estable, control de temperatura y calidad de lote antes de liberar a llenado.']),
    ('Procedimiento de arranque',['Confirmar receta vigente en HMI. Verificar sensor PT-204 y agitador A2. Ejecutar checklist de limpieza y liberacion de calidad.']),
    ('Paradas frecuentes',['Temperatura fuera de rango: revisar sensor, valvula de vapor y calibracion. Humedad fuera de especificacion: revisar materia prima y tiempo de mezcla.']),
    ('Acciones correctivas',['Para falla de sensor temperatura, pasar a modo seguro, notificar mantenimiento, calibrar PT-204 y documentar evento en ticket.'])
])
make_pdf('SOP_L3_Llenado.pdf','SOP Linea L3 Llenado',[
    ('Objetivo',['Mantener llenado estable, minimizar sobrellenado y evitar microparadas por boquilla.']),
    ('Puntos criticos',['Inspeccionar bomba dosificadora, boquillas, presion de aire y ajuste de volumen al inicio de cada turno.']),
    ('Paradas frecuentes',['Microparadas por boquilla: limpiar boquillas y validar particulas. Falla bomba dosificadora: revisar filtro, sello mecanico y caudal.']),
    ('Acciones correctivas',['Si hay scrap por sobrellenado, recalibrar volumen, ejecutar prueba de 30 muestras y bloquear producto no conforme.'])
])
make_pdf('Guia_Tickets_Mantenimiento.pdf','Guia de resolucion de tickets',[
    ('Clasificacion',['Alta: impacto directo en produccion o calidad. Media: recurrencia sin detencion total. Baja: mejora o ajuste menor.']),
    ('Flujo',['Registrar sintoma, linea, hora, evidencia y variable de proceso. Consultar SOP relacionado. Definir contencion, causa probable, responsable y fecha compromiso.']),
    ('Ejemplos',['Temperatura inestable: revisar sensor, cableado, PLC y valvula. Caudal inestable: revisar filtro, bomba, sello mecanico y setpoint. Atascos: revisar guias, alimentador y material.'])
])
print('Assets generated')
