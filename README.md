# Automated Resume Parser

An automated system to upload, extract, parse, and catalog resume details (PDF, DOCX, and DOC formats) using Natural Language Processing (NLP), storing structured candidate profiles in a searchable database.

---

## 🏗️ Architecture Diagram

```mermaid
graph TD
    User([User Client])
    UploadZone[Drag-and-Drop / API Upload]
    Queue[Task Queue Service]
    Worker[Celery Worker / Thread Pool]
    ParserEngine[NLP Parsing Engine]
    DB[(PostgreSQL / SQLite)]
    Dashboard[Web Analytics Dashboard]

    User -->|Upload Documents| UploadZone
    UploadZone -->|Store File & Queue Job| Queue
    Queue -->|Process Job| Worker
    Worker -->|Read Text| ParserEngine
    ParserEngine -->|Extract Entities & Skills| DB
    DB -->|Query Metrics & Search| Dashboard
    Dashboard -->|Render Views| User
```

---

## 🗄️ Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users {
        int id PK
        string username
        string email
        string password_hash
    }
    
    candidates {
        int id PK
        string name
        string email
        string phone
        string address
        string linkedin
        string github
        float experience_years
        text education
        datetime created_at
    }
    
    skills {
        int id PK
        string skill_name
    }
    
    candidate_skills {
        int candidate_id FK
        int skill_id FK
    }
    
    resumes {
        int id PK
        int candidate_id FK
        string original_filename
        text parsed_text
        datetime upload_date
    }
    
    candidates ||--o{ resumes : "has"
    candidates ||--o{ candidate_skills : "has"
    skills ||--o{ candidate_skills : "has"
```

---

## 🚀 Getting Started

This application features a **Dual-Mode** execution system. It runs locally using lightweight background threads and SQLite, or deploys at scale using Celery, Redis, and PostgreSQL via Docker Compose.

### Option 1: Local Quickstart (SQLite & Local Threads)

No Docker or PostgreSQL services required. Standard SQLite and background thread pools will be used out-of-the-box.

1. **Clone the Repository and Navigate to Root**:
   ```bash
   cd /Users/shyamajmarisetty/.gemini/antigravity/scratch/automated_resume_parser
   ```

2. **Create a Virtual Environment & Activate**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Generate Sample Resumes** (PDF & DOCX provided to test the upload instantly):
   ```bash
   python generate_samples.py
   ```

5. **Start Flask Server**:
   ```bash
   python run.py
   ```
   *The application will start at: `http://localhost:5001`.*
   *Standard skills will pre-seed on the first run, and SQLite db (`resume_parser.db`) is generated automatically.*

---

### Option 2: Docker Compose (PostgreSQL, Redis & Celery)

Full production deployment with PostgreSQL database, Redis broker, and asynchronous Celery workers.

1. **Make sure Docker is running on your system.**
2. **Generate Sample Resumes** (if not already done):
   ```bash
   python generate_samples.py
   ```
3. **Start Containers**:
   ```bash
   docker-compose up --build
   ```
   *This starts:*
   * `resume_db`: PostgreSQL Database
   * `resume_redis`: Redis Task Broker
   * `resume_web`: Flask Gunicorn app (exposed on port `5001`)
   * `resume_worker`: Celery background parsing worker

---

## 🔒 Default User Account
To access the dashboard, register a new account on the UI registration screen, or use the forms.
Authentication is secured via Session cookies, password hashing with Werkzeug, rate limiting, XSS validation, and CSRF protection.

---

## 🧪 Running Tests

The test suite validates NLP entity extractions, authentication controls, API routes, and database integrity.

Run all tests:
```bash
python -m unittest discover tests
```

---

## 🔌 REST API Documentation

All API endpoints return JSON payloads. CSRF is bypassed for the `/api/` prefix.

### 1. Upload Resumes
* **Endpoint**: `POST /api/upload`
* **Content-Type**: `multipart/form-data`
* **Payload**: Form-data with one or more fields named `files` (files: `.pdf`, `.docx`, `.doc`)
* **Response (202 Accepted)**:
```json
{
  "message": "Upload request processed",
  "results": [
    {
      "filename": "John_Doe_Resume.pdf",
      "resume_id": 1,
      "status": "processing"
    }
  ]
}
```

### 2. Search Candidates (Advanced Filter)
* **Endpoint**: `GET /api/search`
* **Parameters**:
  * `name` (optional): search string matching name
  * `skill` (optional): search string matching skill tags
  * `degree` (optional): search string matching education text block
  * `experience` (optional): minimum experience years (float)
* **Response (200 OK)**:
```json
{
  "candidates": [
    {
      "id": 1,
      "name": "John Doe",
      "email": "john.doe@email.com",
      "phone": "123-456-7890",
      "experience_years": 5.0,
      "education": {
        "degree": "Bachelor of Science in Computer Science",
        "school": "Stanford University",
        "graduation_year": "2018",
        "gpa": "GPA: 3.8/4.0"
      },
      "skills": ["Python", "Flask", "PostgreSQL", "Docker", "Git"]
    }
  ]
}
```

### 3. List All Candidates (Paginated)
* **Endpoint**: `GET /api/candidates`
* **Parameters**:
  * `page` (default: 1)
  * `per_page` (default: 10)
* **Response (200 OK)**: Returns list of candidates with total counts and pagination page metadata.

### 4. Retrieve Candidate Profile
* **Endpoint**: `GET /api/candidate/<id>`
* **Response (200 OK)**: Detailed JSON representation of a candidate's info.

### 5. Update Candidate Profile
* **Endpoint**: `PUT /api/candidate/<id>`
* **Content-Type**: `application/json`
* **Payload**:
```json
{
  "name": "John Doe Jr.",
  "email": "john.new@email.com",
  "experience_years": 6.0,
  "skills": ["Python", "Flask", "Kubernetes"],
  "education": {
    "degree": "Master of Science in CS",
    "school": "Stanford University",
    "graduation_year": "2020",
    "gpa": "4.0/4.0"
  }
}
```
* **Response (200 OK)**: Confirmation message and updated records.

### 6. Delete Candidate Profile
* **Endpoint**: `DELETE /api/candidate/<id>`
* **Response (200 OK)**:
```json
{
  "message": "Candidate 1 deleted successfully"
}
```
