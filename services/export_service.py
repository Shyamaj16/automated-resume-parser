import csv
import io
import json

def export_candidates_to_csv(candidates):
    """
    Generates a CSV string representing the candidate list.
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write Headers
    writer.writerow([
        'ID', 'Name', 'Email', 'Phone', 'Address', 
        'LinkedIn', 'GitHub', 'Experience (Years)', 
        'Degree', 'Institution', 'Graduation Year', 'GPA', 'Skills'
    ])
    
    for c in candidates:
        degree = 'N/A'
        school = 'N/A'
        year = 'N/A'
        gpa = 'N/A'
        
        if c.education:
            try:
                edu = json.loads(c.education)
                degree = edu.get('degree', 'N/A')
                school = edu.get('school', 'N/A')
                year = edu.get('graduation_year', 'N/A')
                gpa = edu.get('gpa', 'N/A')
            except Exception:
                degree = c.education
                
        skills = ", ".join([s.skill_name for s in c.skills])
        
        writer.writerow([
            c.id, 
            c.name, 
            c.email or '', 
            c.phone or '', 
            c.address or '',
            c.linkedin or '', 
            c.github or '', 
            c.experience_years or 0.0,
            degree, 
            school, 
            year, 
            gpa, 
            skills
        ])
        
    return output.getvalue()
