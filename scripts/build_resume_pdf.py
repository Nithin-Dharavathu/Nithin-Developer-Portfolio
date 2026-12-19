"""Script to generate a pristine, professional, ATS-friendly PDF resume

from Nithin's official AI Engineer resume document.
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT


def generate_pdf(output_path: str):
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.45 * inch,
        bottomMargin=0.45 * inch
    )

    styles = getSampleStyleSheet()

    # Custom styles
    name_style = ParagraphStyle(
        'DocName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=2
    )

    tagline_style = ParagraphStyle(
        'DocTagline',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#ea580c'),  # Vibrant Coral/Orange accent
        spaceAfter=3
    )

    contact_style = ParagraphStyle(
        'DocContact',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#475569')
    )

    section_heading = ParagraphStyle(
        'DocSectionHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=colors.HexColor('#0f172a'),
        textTransform='uppercase',
        spaceBefore=7,
        spaceAfter=2
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=colors.HexColor('#1e293b')
    )

    bullet_style = ParagraphStyle(
        'DocBullet',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        leftIndent=12,
        textColor=colors.HexColor('#1e293b'),
        spaceAfter=1.5
    )

    item_title_left = ParagraphStyle(
        'ItemTitleLeft',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#0f172a')
    )

    item_title_right = ParagraphStyle(
        'ItemTitleRight',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        alignment=TA_RIGHT,
        textColor=colors.HexColor('#64748b')
    )

    item_subtitle = ParagraphStyle(
        'ItemSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor('#ea580c'),
        spaceAfter=2
    )

    story = []

    # Header
    story.append(Paragraph("NITHIN DHARAVATHU", name_style))
    story.append(Paragraph("AI Engineer | Python, FastAPI, LLMs &amp; RAG", tagline_style))

    contact_line = (
        "Hyderabad, India &bull; +91 6304801278 &bull; "
        "<a href='mailto:nithindharavath01@gmail.com' color='#0284c7'>nithindharavath01@gmail.com</a> &bull; "
        "<a href='https://www.linkedin.com/in/nithin-dharavathu' color='#0284c7'>LinkedIn</a> &bull; "
        "<a href='https://github.com/Nithin-Dharavathu' color='#0284c7'>GitHub</a> &bull; "
        "<a href='https://portfolio-website-phi-three-52.vercel.app' color='#0284c7'>Portfolio</a>"
    )
    story.append(Paragraph(contact_line, contact_style))
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cbd5e1'), spaceBefore=2, spaceAfter=4))

    # Professional Summary
    story.append(Paragraph("PROFESSIONAL SUMMARY", section_heading))
    summary_text = (
        "AI &amp; ML graduate and Python Backend Developer building production-oriented Generative AI applications with "
        "FastAPI, LLMs, RAG, semantic search, and LangGraph agents. Built an AI-powered incident-management platform "
        "with Qdrant-based retrieval, tool-calling agents, human-in-the-loop review, Dockerized CI/CD, and Grafana "
        "observability. Experienced in integrating ML models into REST APIs through Microsoft and EY internships. "
        "Seeking a Generative AI Engineer role to build reliable, scalable, and production-ready LLM systems."
    )
    story.append(Paragraph(summary_text, body_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e2e8f0'), spaceBefore=4, spaceAfter=4))

    # Technical Skills
    story.append(Paragraph("TECHNICAL SKILLS", section_heading))
    skills = [
        ("Agentic AI:", "LLM Integration, RAG, Semantic Search, Tool Calling, Prompt Engineering, Human-in-the-Loop, MCP."),
        ("AI Frameworks:", "LangChain, LangGraph, LangSmith, HuggingFace, Scikit-learn, XGBoost, ML fundamentals."),
        ("Testing:", "Playwright Automation, STLC, Regression Testing, Boundary Analysis, Pytest, API Testing."),
        ("Tools & Practices:", "Git, GitHub, Grafana, n8n, Debugging &amp; Performance Optimization."),
        ("Backend & APIs:", "Python, FastAPI, REST APIs, Pydantic, SQLAlchemy, JWT."),
        ("Cloud & DevOps:", "AWS S3, Docker, GitHub Actions (CI/CD), Vercel."),
        ("Databases:", "PostgreSQL, MySQL, SQLite, Qdrant (Vector DB)."),
        ("Languages:", "Python, JavaScript."),
    ]
    for label, desc in skills:
        line = f"<b>{label}</b> {desc}"
        story.append(Paragraph(line, body_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e2e8f0'), spaceBefore=4, spaceAfter=4))

    # Projects
    story.append(Paragraph("PROJECTS", section_heading))

    # Project 1
    t1 = Table([
        [Paragraph("AI-Powered Incident &amp; Management Support System", item_title_left),
         Paragraph("Personal Project", item_title_right)]
    ], colWidths=[5.2 * inch, 2.3 * inch])
    t1.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0)]))
    story.append(t1)
    story.append(Paragraph("&bull; Built a RAG-based incident-management API using FastAPI, LangChain, LangGraph, and Qdrant; implemented semantic retrieval, tool-calling agents, and human-in-the-loop approval for high-risk incident actions.", bullet_style))
    story.append(Paragraph("&bull; Automated incident classification and root-cause analysis with LLM-powered workflows, reducing manual triage effort and generating structured incident summaries.", bullet_style))
    story.append(Paragraph("&bull; Containerized Automated incident classification and root-cause analysis with LLM-powered workflows, reducing manual triage effort and generating structured incident summaries.", bullet_style))
    story.append(Spacer(1, 3))

    # Project 2
    t2 = Table([
        [Paragraph("Tool-Argumented LangGraph Assistant", item_title_left),
         Paragraph("Personal Project", item_title_right)]
    ], colWidths=[5.2 * inch, 2.3 * inch])
    t2.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0)]))
    story.append(t2)
    story.append(Paragraph("&bull; Designed a LangGraph state machine that routes model responses to tools and back to the assistant; added SQLite checkpointing keyed by thread ID to preserve conversation state across API requests. Connected heterogeneous tools to the model&mdash;a validated arithmetic function, DuckDuckGo search, and a PDF retrieval pipeline&mdash;using LangChain tool schemas and LangGraph&rsquo;s ToolNode for dispatch and execution.", bullet_style))
    story.append(Paragraph("&bull; Implemented end-to-end streamed chat across FastAPI and Streamlit: the backend emits model chunks, while the UI consumes them incrementally and loads saved thread history through a separate API endpoint.", bullet_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e2e8f0'), spaceBefore=4, spaceAfter=4))

    # Experience
    story.append(Paragraph("EXPERIENCE", section_heading))

    # Exp 1
    te1 = Table([
        [Paragraph("Freelance Web Developer", item_title_left),
         Paragraph("2026 &ndash; Present", item_title_right)]
    ], colWidths=[5.2 * inch, 2.3 * inch])
    te1.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0)]))
    story.append(te1)
    story.append(Paragraph("&bull; Built AI-enabled booking and business websites using Python/FastAPI backends, REST APIs, and LLM-powered features such as automated customer inquiries and service recommendations; managed requirements, deployment, and client communication end to end.", bullet_style))
    story.append(Spacer(1, 2))

    # Exp 2
    te2 = Table([
        [Paragraph("Azure Intern, Microsoft", item_title_left),
         Paragraph("May 2025 &ndash; June 2025", item_title_right)]
    ], colWidths=[5.2 * inch, 2.3 * inch])
    te2.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0)]))
    story.append(te2)
    story.append(Paragraph("&bull; Built a reproducible scikit-learn pipeline for insurance premium prediction, including feature engineering, categorical encoding, and a fixed train/test split. Persisted the fitted pipeline and evaluation metadata to ensure consistent preprocessing between model training and inference.", bullet_style))
    story.append(Paragraph("&bull; Served Random Forest and XGBoost models through a FastAPI REST API with Pydantic validation, prediction checks.", bullet_style))
    story.append(Spacer(1, 2))

    # Exp 3
    te3 = Table([
        [Paragraph("NextGen Intern, EY", item_title_left),
         Paragraph("Feb 2025 &ndash; March 2025", item_title_right)]
    ], colWidths=[5.2 * inch, 2.3 * inch])
    te3.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0)]))
    story.append(te3)
    story.append(Paragraph("&bull; Developed secure expense CRUD workflows with per-user ownership checks, input validation, password hashing.", bullet_style))
    story.append(Paragraph("&bull; Built date-filtered spending summaries and category breakdowns by separating database queries from Flask routes. Added tests for expense operations and profile date filtering using SQLite.", bullet_style))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor('#e2e8f0'), spaceBefore=4, spaceAfter=4))

    # Education
    story.append(Paragraph("EDUCATION", section_heading))
    tedu = Table([
        [Paragraph("<b>B.Tech, Computer Engineering (AI &amp; ML)</b> &ndash; Vaagdevi College of Engineering, Warangal", body_style),
         Paragraph("2026", item_title_right)]
    ], colWidths=[6.2 * inch, 1.3 * inch])
    tedu.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('BOTTOMPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 0)]))
    story.append(tedu)
    story.append(Paragraph("CGPA/Percentage: 74.6%", body_style))

    doc.build(story)
    print(f"Successfully generated {output_path}")


if __name__ == '__main__':
    generate_pdf("static/resume/nithin-resume.pdf")
