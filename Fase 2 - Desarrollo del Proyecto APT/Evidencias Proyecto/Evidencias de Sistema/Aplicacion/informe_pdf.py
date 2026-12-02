"""Generación del Informe de Seguimiento en PDF (reportlab). Usa los mismos datos que la pantalla /informe."""
import io
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether

MESES = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre']
AZUL, GRIS, LINEA = colors.HexColor("#1F3A5F"), colors.HexColor("#5B6B7F"), colors.HexColor("#D5DEE9")
FONDO = {"ok": colors.HexColor("#DDF3E4"), "aviso": colors.HexColor("#FFF3C4"), "alerta": colors.HexColor("#F9D6D5"), "info": colors.HexColor("#EEF2F7")}
LUZ = {"verde": colors.HexColor("#2E9E5B"), "amarillo": colors.HexColor("#E8B100"), "rojo": colors.HexColor("#D64545")}
LUZ_TXT = {"verde": "En Orden", "amarillo": "Por Revisar", "rojo": "Acción Inmediata"}

def _estilos():
    b = dict(fontName="Helvetica", textColor=colors.HexColor("#1B2733"))
    return {
        "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, textColor=AZUL, leading=24),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=13, textColor=AZUL, leading=16, spaceBefore=10, spaceAfter=2),
        "sub": ParagraphStyle("sub", fontSize=9.5, textColor=GRIS, leading=13, **{k: v for k, v in b.items() if k != "textColor"}),
        "n": ParagraphStyle("n", fontSize=9.5, leading=13, **b),
        "s": ParagraphStyle("s", fontSize=8.2, leading=10.5, **b),
        "sg": ParagraphStyle("sg", fontSize=8, leading=10.5, textColor=GRIS, fontName="Helvetica"),
        "th": ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white),
    }

def construir_pdf(d, area_nombre, titulo, fecha, que_hacer):
    E = _estilos(); buf = io.BytesIO()
    hoy = d["hoy"]; cuenta, total, r = d["cuenta"], d["total"], d["resumen"]
    P = lambda t, st="n": Paragraph(escape(str(t)), E[st])
    PB = lambda t, st="n": Paragraph(t, E[st])   # permite <b>
    def pie(c, doc):
        c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(GRIS)
        c.drawString(15*mm, 8*mm, "Transparenta · Informe de Seguimiento · Datos ficticios, con fines académicos")
        c.drawRightString(landscape(A4)[0]-15*mm, 8*mm, f"Página {doc.page}")
        c.setStrokeColor(LINEA); c.line(15*mm, 11.5*mm, landscape(A4)[0]-15*mm, 11.5*mm); c.restoreState()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=15*mm, rightMargin=15*mm, topMargin=13*mm, bottomMargin=16*mm,
                            title="Informe de Seguimiento · Transparenta", author="Transparenta")
    W = landscape(A4)[0] - 30*mm
    S = []
    S += [P("Informe de Seguimiento", "h1"),
          P("Estado de cumplimiento de los Datos Personales, apto para su entrega a una auditoría o a la autoridad que lo requiera.", "sub"), Spacer(1, 6)]

    alcance = f"Área de {area_nombre}" if area_nombre else "Las cuatro áreas de la empresa"
    info = Table([[PB("<font color='#5B6B7F'>EMPRESA</font><br/><b>Nexa Soluciones TI</b> (datos ficticios)"),
                   PB(f"<font color='#5B6B7F'>FECHA DE EMISIÓN</font><br/><b>{hoy.day} de {MESES[hoy.month-1]} de {hoy.year}</b>"),
                   PB(f"<font color='#5B6B7F'>ALCANCE</font><br/><b>{escape(alcance)}</b>")]], colWidths=[W/3]*3)
    info.setStyle(TableStyle([("BOX", (0,0), (-1,-1), .6, LINEA), ("BACKGROUND", (0,0), (-1,-1), colors.HexColor("#F7FAFD")),
                              ("TOPPADDING", (0,0), (-1,-1), 7), ("BOTTOMPADDING", (0,0), (-1,-1), 7), ("LEFTPADDING", (0,0), (-1,-1), 9)]))
    S += [info, Spacer(1, 8)]

    # Conclusión general
    if total == 0:
        fondo, txt = FONDO["info"], "Aún no existen Tratamientos registrados."
    elif cuenta["rojo"] == 0 and cuenta["amarillo"] == 0:
        fondo, txt = FONDO["ok"], f"<b>Cumplimiento Total.</b> Los {total} Tratamientos se encuentran en orden, sin Brechas."
    else:
        fondo = FONDO["alerta"] if cuenta["rojo"] else FONDO["aviso"]
        partes = []
        if cuenta["rojo"]: partes.append(f"<b>{cuenta['rojo']}</b> requieren acción inmediata")
        if cuenta["amarillo"]: partes.append(f"<b>{cuenta['amarillo']}</b> se encuentran por revisar")
        txt = (f"<b>Cumplimiento Parcial.</b> {cuenta['verde']} de {total} Tratamientos se encuentran en orden ({r['pct_orden']} %). "
               + " y ".join(partes) + ".<br/><font color='#5B6B7F'>Se considera «En Orden» un Tratamiento sin Brechas: cuenta con Base de Licitud, "
               "Plazo de Conservación definido y vigente, Contrato vigente con los Terceros Receptores y Revisión confirmada por una persona.</font>")
    c = Table([[PB("<b>Conclusión General</b>", "n")], [PB(txt)]], colWidths=[W])
    c.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,-1), fondo), ("BOX", (0,0), (-1,-1), .6, LINEA),
                           ("TOPPADDING", (0,0), (-1,-1), 5), ("BOTTOMPADDING", (0,0), (-1,-1), 5), ("LEFTPADDING", (0,0), (-1,-1), 9)]))
    S += [c]

    # Ciclo de vida
    S += [P("Ciclo de Vida de los Datos", "h2"),
          P("Según la Ley, los Datos Personales recorren cinco etapas. Estado de cada una a la fecha de emisión.", "sg"), Spacer(1, 4)]
    filas = [[P("Etapa", "th"), P("Qué se Verifica", "th"), P("Resultado", "th"), P("Estado", "th")]]
    est = []
    for i, e in enumerate(d["ciclo"], start=1):
        ok = e["atencion"] == 0
        filas.append([P(f"{e['n']}. {e['nombre']}", "s"), P(e["pregunta"], "s"), P(e["txt"], "s"),
                      P("Sin Pendientes" if ok else f"{e['atencion']} con Acción Pendiente", "s")])
        est.append(("BACKGROUND", (3, i), (3, i), FONDO["ok"] if ok else (FONDO["alerta"] if e["c"]["alerta"] else FONDO["aviso"])))
    t = Table(filas, colWidths=[W*.15, W*.35, W*.30, W*.20], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), AZUL), ("GRID", (0,0), (-1,-1), .4, LINEA), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                           ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)] + est))
    S += [t]

    # Seguimiento
    S += [P("Seguimiento de cada Tratamiento", "h2"),
          PB(f"Cada fila corresponde a un Tratamiento y cada columna a una etapa. Se ordenan por prioridad. Tratamientos suprimidos: <b>{d['suprimidos']}</b>.", "sg"), Spacer(1, 4)]
    claves = [e["k"] for e in d["ciclo"]]
    cab = [P("Tratamiento", "th"), P("Semáforo", "th")] + [P(f"{e['n']}. {e['nombre']}", "th") for e in d["ciclo"]]
    filas = [cab]; est = []
    for i, f in enumerate(d["filas"], start=1):
        fila = [PB(f"<b>{escape(titulo(f['t']['actividad']))}</b><br/><font color='#5B6B7F'>{escape(f['t']['area_nombre'])}</font>", "s"),
                PB(f"<font color='white'><b>{LUZ_TXT[f['semaforo']]}</b></font>", "s")]
        est.append(("BACKGROUND", (1, i), (1, i), LUZ[f["semaforo"]]))
        for j, k in enumerate(claves, start=2):
            estado, texto = f["etapas"][k]
            fila.append(P(texto, "s")); est.append(("BACKGROUND", (j, i), (j, i), FONDO[estado]))
        filas.append(fila)
    if len(filas) == 1: filas.append([P("No hay Tratamientos.", "s")] + [""]*6)
    t = Table(filas, colWidths=[W*.19, W*.09] + [W*.144]*5, repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), AZUL), ("GRID", (0,0), (-1,-1), .4, LINEA), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                           ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4)] + est))
    S += [t]

    # Brechas
    S += [P("Brechas Pendientes", "h2"), P("Brechas por resolver y Acción Correctiva recomendada en cada caso.", "sg"), Spacer(1, 4)]
    if not d["pendientes"]:
        S += [P("No hay Brechas pendientes.", "n")]
    for f in d["pendientes"]:
        bloque = [PB(f"<b>{escape(titulo(f['t']['actividad']))}</b> <font color='#5B6B7F'>· {escape(f['t']['area_nombre'])} · {LUZ_TXT[f['semaforo']]}</font>", "n"), Spacer(1, 2)]
        filas = [[PB(f"<b>{escape(g)}</b>", "s"), PB(f"{escape(tx)}<br/><font color='#5B6B7F'><b>Acción Correctiva:</b> {escape(que_hacer(tx))}</font>", "s")] for g, tx in f["brechas"]]
        tb = Table(filas, colWidths=[W*.08, W*.92])
        tb.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, LINEA), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                                ("BACKGROUND", (0,0), (0,-1), FONDO["aviso"]), ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
        bloque += [tb, Spacer(1, 6)]
        S.append(KeepTogether(bloque))

    # Bitácora
    S += [P("Últimas Decisiones Registradas", "h2"),
          P("Extracto de la Bitácora de Decisiones: acredita que cada decisión fue confirmada por una persona.", "sg"), Spacer(1, 4)]
    filas = [[P(x, "th") for x in ("Fecha", "Acción", "Tratamiento", "Responsable")]]
    for b in d["movs"]:
        filas.append([P(fecha(b["fecha_hora"]), "s"), P(b["accion"], "s"), P(titulo(b["actividad"]) if b["actividad"] else "—", "s"), P(titulo(b["usuario"]), "s")])
    if len(filas) == 1: filas.append([P("Aún no hay decisiones registradas.", "s"), "", "", ""])
    t = Table(filas, colWidths=[W*.15, W*.30, W*.35, W*.20], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), AZUL), ("GRID", (0,0), (-1,-1), .4, LINEA), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
                           ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3)]))
    S += [t, Spacer(1, 10),
          PB("<b>Nota:</b> informe generado por Transparenta, herramienta de apoyo para el cumplimiento de la Ley N° 21.719. "
             "Sus reglas no reemplazan el Análisis Jurídico. Datos ficticios, con fines académicos.", "sg")]
    doc.build(S, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()
