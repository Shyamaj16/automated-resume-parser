import os
import re
from datetime import datetime
import spacy
import pdfplumber
import docx

# Lazy loaded spacy NLP model
nlp = None

def get_nlp():
    global nlp
    if nlp is None:
        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            # Download the lightweight model if not present
            from spacy.cli import download
            download("en_core_web_sm")
            nlp = spacy.load("en_core_web_sm")
    return nlp

# Predefined common skill list for parsing
SKILL_KEYWORDS = [
    # Languages
    'python', 'javascript', 'java', 'c++', 'c#', 'ruby', 'php', 'swift', 'go', 'golang', 'rust', 'kotlin', 'typescript', 'scala', 'r', 'sql', 'html', 'css',
    # Frontend
    'react', 'angular', 'vue', 'svelte', 'jquery', 'bootstrap', 'tailwind', 'next.js', 'nextjs', 'nuxt.js', 'gatsby', 'ember', 'backbone',
    # Backend / Frameworks
    'django', 'flask', 'fastapi', 'spring boot', 'express', 'nest.js', 'laravel', 'symfony', 'asp.net', 'rails', 'node.js', 'nodejs', 'koa',
    # Databases
    'postgresql', 'mysql', 'sqlite', 'mongodb', 'redis', 'cassandra', 'elasticsearch', 'mariadb', 'oracle', 'dynamodb', 'firebase',
    # Cloud & DevOps
    'aws', 'gcp', 'azure', 'docker', 'kubernetes', 'jenkins', 'git', 'github', 'gitlab', 'ansible', 'terraform', 'ci/cd', 'nginx', 'apache',
    # AI / ML / Data Science
    'pytorch', 'tensorflow', 'scikit-learn', 'numpy', 'pandas', 'scipy', 'spacy', 'nltk', 'keras', 'opencv', 'tableau', 'powerbi', 'matplotlib', 'seaborn',
    # Methodologies & General
    'agile', 'scrum', 'jira', 'microservices', 'graphql', 'rest api', 'soap', 'grpc', 'linux', 'unix', 'bash', 'shell scripting'
]

def extract_text_from_pdf(filepath):
    text = ""
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text

def extract_text_from_docx(filepath):
    doc = docx.Document(filepath)
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    # Extract text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text]
            text += " | ".join(row_text) + "\n"
    return text

def extract_text(filepath):
    _, ext = os.path.splitext(filepath.lower())
    if ext == '.pdf':
        return extract_text_from_pdf(filepath)
    elif ext in ['.docx', '.doc']:
        # Note: If it's a legacy .doc, docx will fail. We'll handle docx and wrap it in try-except
        try:
            return extract_text_from_docx(filepath)
        except Exception:
            # Fallback for plain text or legacy read if it raises
            with open(filepath, 'r', errors='ignore') as f:
                return f.read()
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

def extract_name(text, spacy_nlp):
    # Method 1: Check top lines for clean 2-3 word sequences (typical resume header)
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    skip_keywords = {'resume', 'curriculum', 'vitae', 'cv', 'contact', 'profile', 'summary', 'experience', 'education', 'skills'}
    
    for line in lines[:5]:
        words = line.split()
        if 2 <= len(words) <= 4 and all(w.isalpha() for w in words):
            if not any(w.lower() in skip_keywords for w in words):
                return line

    # Method 2: Fallback to spaCy NER PERSON entity
    doc = spacy_nlp(text[:1000])
    for ent in doc.ents:
        if ent.label_ == "PERSON":
            name = ent.text.strip()
            if 3 < len(name) < 50 and '\n' not in name:
                return name
                
    return "Unknown Candidate"

def extract_contact_info(text):
    # Email Regex
    email_match = re.search(r'\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b', text)
    email = email_match.group(0) if email_match else None

    # Phone Regex
    phone_pattern = r'\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b|\b\d{10,12}\b'
    phone_match = re.search(phone_pattern, text)
    phone = phone_match.group(0) if phone_match else None

    # Social Profiles
    linkedin_match = re.search(r'\b(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+\b', text, re.IGNORECASE)
    linkedin = linkedin_match.group(0) if linkedin_match else None

    github_match = re.search(r'\b(?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9_-]+\b', text, re.IGNORECASE)
    github = github_match.group(0) if github_match else None

    # Address Heuristic
    address = None
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    address_keywords = ['street', 'road', 'avenue', 'lane', 'drive', 'court', 'circle', 'state', 'country', 'city', 'zip', 'postal', 'address']
    # Scan lines at the top or lines matching postal codes
    for line in lines[:15]:
        if any(kw in line.lower() for kw in address_keywords) or re.search(r'\b\d{5}(?:-\d{4})?\b', line):
            if len(line) < 100 and not '@' in line:
                address = line
                break

    return email, phone, linkedin, github, address

def extract_skills(text):
    found_skills = []
    # Match skills case-insensitively using word boundaries
    for skill in SKILL_KEYWORDS:
        # Escape skill for regex
        escaped_skill = re.escape(skill)
        # Use word boundaries, handle skills like C++ or C# manually
        if skill in ['c++', 'c#', 'next.js', 'node.js', 'nuxt.js', 'nest.js']:
            pattern = r'(?:^|[\s,;:])' + escaped_skill + r'(?:$|[\s,;:])'
        else:
            pattern = r'\b' + escaped_skill + r'\b'
            
        if re.search(pattern, text, re.IGNORECASE):
            # Format nicely
            fmt_skill = skill.upper() if len(skill) <= 3 or skill in ['next.js', 'node.js', 'nuxt.js', 'nest.js', 'spring boot'] else skill.title()
            found_skills.append(fmt_skill)
    return list(set(found_skills))

def extract_experience_years(text):
    year_range_pattern = r'\b(19\d{2}|20\d{2})\s*[-–—to]+\s*(19\d{2}|20\d{2}|[Pp]resent)\b'
    matches = re.findall(year_range_pattern, text)
    
    current_year = datetime.now().year
    ranges = []
    for start, end in matches:
        start_yr = int(start)
        end_yr = current_year if end.lower() == 'present' else int(end)
        if 1950 < start_yr <= current_year and 1950 < end_yr <= current_year and end_yr >= start_yr:
            duration = end_yr - start_yr
            duration = max(0.5, float(duration))
            ranges.append((start_yr, end_yr, duration))
            
    if ranges:
        min_start = min(r[0] for r in ranges)
        max_end = max(r[1] for r in ranges)
        span = max_end - min_start
        sum_durations = sum(r[2] for r in ranges)
        return round(min(sum_durations, float(span)), 1)
        
    # Regex fallback for explicit experience statements
    exp_mention = re.search(r'\b(\d{1,2})\+?\s*years?\s+of\s+(?:work\s+)?experience\b', text, re.IGNORECASE)
    if exp_mention:
        return float(exp_mention.group(1))
        
    return 0.0

def extract_section_list(text, section_keywords):
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    items = []
    in_section = False
    
    stop_keywords = ['experience', 'education', 'skills', 'projects', 'achievements', 'languages', 'certifications', 'contact', 'summary']
    
    for line in lines:
        # Check if we hit the section header
        if any(keyword in line.lower() for keyword in section_keywords) and len(line) < 30:
            in_section = True
            continue
        if in_section:
            # Stop if we hit a different section header
            if any(k in line.lower() for k in stop_keywords) and not any(keyword in line.lower() for keyword in section_keywords) and len(line) < 30:
                in_section = False
            else:
                clean_line = re.sub(r'^[-*•\d\.\s]+', '', line).strip()
                if clean_line and len(clean_line) > 3 and len(clean_line) < 150:
                    items.append(clean_line)
                    
    return items

def extract_education(text, spacy_nlp):
    lines = [line.strip() for line in text.split('\n') if line.strip()]
    
    # Try to find the Education section
    education_keywords = ['education', 'academic', 'qualification', 'studies']
    edu_section_lines = []
    in_edu_section = False
    
    stop_keywords = ['experience', 'skills', 'projects', 'achievements', 'languages', 'certifications', 'summary']
    
    for line in lines:
        if any(keyword in line.lower() for keyword in education_keywords) and len(line) < 30:
            in_edu_section = True
            continue
        if in_edu_section:
            if any(k in line.lower() for k in stop_keywords) and len(line) < 30:
                in_edu_section = False
            else:
                edu_section_lines.append(line)
                
    search_lines = edu_section_lines if edu_section_lines else lines
    
    degree_keywords = [
        r'\bB\.?S\.?(?:c)?\b', r'\bM\.?S\.?(?:c)?\b', r'\bB\.?Tech\b', r'\bM\.?Tech\b', 
        r'\bPh\.?D\b', r'\bM\.?B\.?A\b', r'\bB\.?B\.?A\b', r'\bBachelor(?:s)?\b', r'\bMaster(?:s)?\b',
        r'\bB\.?A\b', r'\bM\.?A\b'
    ]
    school_keywords = [r'University', r'College', r'Institute', r'Academy', r'School', r'IIT', r'NIT']
    
    found_degrees = []
    found_schools = []
    found_years = []
    found_gpas = []
    
    for line in search_lines:
        for deg_pat in degree_keywords:
            match = re.search(deg_pat, line, re.IGNORECASE)
            if match and match.group(0) not in found_degrees:
                found_degrees.append(match.group(0))
        
        for school_pat in school_keywords:
            if re.search(school_pat, line, re.IGNORECASE) and len(line) < 100:
                found_schools.append(line)
                
        year_matches = re.findall(r'\b(19\d{2}|20\d{2})\b', line)
        for y in year_matches:
            if y not in found_years:
                found_years.append(y)
                
        gpa_match = re.search(r'\b(?:gpa|cgpa)\b\s*[:\-]?\s*([0-9.]+)(?:\s*/\s*[0-9.]+)?', line, re.IGNORECASE)
        if gpa_match:
            found_gpas.append(gpa_match.group(0))
            
    degree = ", ".join(found_degrees) if found_degrees else "Not Specified"
    school = ", ".join(found_schools) if found_schools else "Not Specified"
    year = found_years[-1] if found_years else "Not Specified"
    gpa = found_gpas[0] if found_gpas else "Not Specified"
    
    return {
        "degree": degree,
        "school": school,
        "graduation_year": year,
        "gpa": gpa
    }

def parse_resume_content(filepath):
    text = extract_text(filepath)
    spacy_nlp = get_nlp()
    
    name = extract_name(text, spacy_nlp)
    email, phone, linkedin, github, address = extract_contact_info(text)
    skills = extract_skills(text)
    experience_years = extract_experience_years(text)
    education = extract_education(text, spacy_nlp)
    
    # Extract additional optional details
    certifications = extract_section_list(text, ['certification', 'certificate', 'credential'])
    projects = extract_section_list(text, ['project', 'portfolio'])
    languages = extract_section_list(text, ['language', 'linguistic'])
    achievements = extract_section_list(text, ['achievement', 'award', 'honors', 'accomplishment'])
    
    return {
        "name": name,
        "email": email,
        "phone": phone,
        "address": address,
        "linkedin": linkedin,
        "github": github,
        "experience_years": experience_years,
        "education": education,
        "skills": skills,
        "certifications": certifications,
        "projects": projects,
        "languages": languages,
        "achievements": achievements,
        "parsed_text": text
    }
