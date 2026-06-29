import os
import docx
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def create_pdf_resume(filepath):
    doc = SimpleDocTemplate(filepath, pagesize=letter, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()

    # Styles
    title_style = ParagraphStyle('Title', parent=styles['Heading1'], fontSize=22, spaceAfter=10)
    subtitle_style = ParagraphStyle('Sub', parent=styles['Normal'], fontSize=10, textColor=colors.gray, spaceAfter=15)
    section_style = ParagraphStyle('Sec', parent=styles['Heading2'], fontSize=14, spaceBefore=10, spaceAfter=5)
    body_style = styles['Normal']

    # Header
    story.append(Paragraph("<b>John Doe</b>", title_style))
    story.append(Paragraph("Email: john.doe@email.com | Phone: 123-456-7890 | Address: 123 Main St, Springfield, IL<br/>"
                           "LinkedIn: linkedin.com/in/johndoe | GitHub: github.com/johndoe", subtitle_style))
    
    # Summary
    story.append(Paragraph("<b>Professional Summary</b>", section_style))
    story.append(Paragraph("Highly skilled Software Engineer with 5+ years of experience specializing in Python, backend development, and building REST APIs with Flask and PostgreSQL. Passionate about automating tasks and writing clean, maintainable code.", body_style))
    story.append(Spacer(1, 10))

    # Experience
    story.append(Paragraph("<b>Work Experience</b>", section_style))
    story.append(Paragraph("<b>Senior Backend Developer</b> | TechCorp (2021 - Present)", body_style))
    story.append(Paragraph("- Designed and implemented Python backend services using Flask and SQLAlchemy.<br/>"
                           "- Optimized PostgreSQL database queries, reducing latency by 30%.<br/>"
                           "- Containerized microservices using Docker and orchestrated via Docker Compose.", body_style))
    story.append(Spacer(1, 5))
    story.append(Paragraph("<b>Software Engineer</b> | DevAgency (2018 - 2021)", body_style))
    story.append(Paragraph("- Developed web applications using Javascript, React, and Node.js.<br/>"
                           "- Maintained CI/CD pipelines using Git and Jenkins.", body_style))
    story.append(Spacer(1, 10))

    # Education
    story.append(Paragraph("<b>Education</b>", section_style))
    story.append(Paragraph("<b>Bachelor of Science in Computer Science</b>", body_style))
    story.append(Paragraph("Stanford University, 2014 - 2018<br/>"
                           "GPA: 3.8/4.0 | Achievements: Dean's List, Cum Laude", body_style))
    story.append(Spacer(1, 10))

    # Skills
    story.append(Paragraph("<b>Technical Skills</b>", section_style))
    story.append(Paragraph("Python, Javascript, SQL, Flask, PostgreSQL, React, Docker, Git, CI/CD, Redis, Linux", body_style))
    
    doc.build(story)

def create_docx_resume(filepath):
    doc = docx.Document()
    
    # Header
    p = doc.add_paragraph()
    r = p.add_run("Jane Smith\n")
    r.bold = True
    r.font.size = docx.shared.Pt(22)
    
    p.add_run("Email: jane.smith@email.com | Phone: 987-654-3210\n"
              "LinkedIn: linkedin.com/in/janesmith | GitHub: github.com/janesmith\n"
              "Address: 456 Elm St, Austin, TX")
    
    # Summary
    doc.add_heading("Professional Summary", level=2)
    doc.add_paragraph("Versatile Full-Stack Developer with 3 years of professional experience building modern web applications. Expert in React, Python, and cloud services (AWS). Strong focus on frontend aesthetics and user-centric design.")

    # Skills
    doc.add_heading("Technical Skills", level=2)
    doc.add_paragraph("Python, Javascript, React, Node.js, AWS, PostgreSQL, MongoDB, CSS, HTML, Bootstrap, Tailwind, Git, Agile")

    # Experience
    doc.add_heading("Work Experience", level=2)
    
    p = doc.add_paragraph()
    p.add_run("Full-Stack Developer | CloudTech (2023 - Present)\n").bold = True
    p.add_run("- Built and deployed single page applications using React and Tailwind CSS.\n"
              "- Developed serverless Python backend functions on AWS Lambda.\n"
              "- Participated in Agile sprint planning and scrum meetings.")
              
    p = doc.add_paragraph()
    p.add_run("Associate Software Engineer | WebWorks (2020 - 2023)\n").bold = True
    p.add_run("- Collaborated with designers to convert mockups into responsive HTML/CSS code.\n"
              "- Built RESTful APIs using Node.js, Express, and PostgreSQL.\n"
              "- Tracked bugs and feature requests using Jira.")

    # Education
    doc.add_heading("Education", level=2)
    p = doc.add_paragraph()
    p.add_run("Master of Science in Software Engineering\n").bold = True
    p.add_run("University of Texas, 2018 - 2020\n"
              "CGPA: 3.9/4.0")

    doc.save(filepath)

if __name__ == '__main__':
    target_dir = os.path.join(os.path.dirname(__file__), 'sample_resumes')
    os.makedirs(target_dir, exist_ok=True)
    
    create_pdf_resume(os.path.join(target_dir, 'John_Doe_Resume.pdf'))
    create_docx_resume(os.path.join(target_dir, 'Jane_Smith_Resume.docx'))
    print("Sample resumes generated in: sample_resumes/")
