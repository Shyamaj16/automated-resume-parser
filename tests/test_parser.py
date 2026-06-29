import unittest
from parser.nlp_parser import (
    extract_name, extract_contact_info, extract_skills, 
    extract_experience_years, extract_education, get_nlp
)

class TestParser(unittest.TestCase):
    def setUp(self):
        self.nlp = get_nlp()
        self.sample_resume = """
        John Doe
        Software Engineer
        Email: john.doe@email.com | Phone: 123-456-7890
        Address: 123 Main St, Springfield, IL
        LinkedIn: linkedin.com/in/johndoe | GitHub: github.com/johndoe

        Professional Summary:
        Experienced developer with a strong background in Python, Flask, and React.

        Work Experience:
        Senior Software Developer | TechCorp
        2020 - Present
        - Built Python microservices and Flask backend.

        Software Engineer | DevAgency
        2017 - 2020
        - Developed React frontends.

        Education:
        Bachelor of Science in Computer Science
        Stanford University, 2013 - 2017
        GPA: 3.8/4.0
        """

    def test_extract_name(self):
        name = extract_name(self.sample_resume, self.nlp)
        self.assertEqual(name, "John Doe")

    def test_extract_contact(self):
        email, phone, linkedin, github, address = extract_contact_info(self.sample_resume)
        self.assertEqual(email, "john.doe@email.com")
        self.assertEqual(phone, "123-456-7890")
        self.assertIn("linkedin.com/in/johndoe", linkedin)
        self.assertIn("github.com/johndoe", github)
        self.assertIn("123 Main St", address)

    def test_extract_skills(self):
        skills = extract_skills(self.sample_resume)
        self.assertIn("Python", skills)
        self.assertIn("Flask", skills)
        self.assertIn("React", skills)

    def test_extract_experience(self):
        exp = extract_experience_years(self.sample_resume)
        # Expected duration: 2017-2020 (3 years) + 2020-Present (e.g. 2026 - 2020 = 6 years) => 9 years
        self.assertGreaterEqual(exp, 5.0)

    def test_extract_education(self):
        edu = extract_education(self.sample_resume, self.nlp)
        self.assertIn("Bachelor", edu["degree"])
        self.assertIn("Stanford University", edu["school"])
        self.assertEqual(edu["graduation_year"], "2017")
        self.assertIn("3.8", edu["gpa"])

if __name__ == '__main__':
    unittest.main()
