"""Generate demo resume PDFs: pip install fpdf2 && python samples/make_samples.py"""
from pathlib import Path

from fpdf import FPDF

RESUMES = {
    "jane_doe.pdf": """Jane Doe
jane.doe@example.com | +1 415-555-0132 | San Francisco, CA
Summary
Backend engineer who enjoys building reliable APIs.
Experience
Senior Software Engineer, Acme Corp | Jan 2021 - Present
- Built FastAPI microservices on AWS with Docker and Kubernetes
- Cut PostgreSQL query latency by 40% with Redis caching
Software Engineer, Globex | Jun 2018 - Dec 2020
- Developed REST APIs in Python and Django
- Set up CI/CD pipelines with Jenkins and Git
Education
B.S. Computer Science, UC Berkeley, 2018
Skills
Python, FastAPI, Django, PostgreSQL, Redis, AWS, Docker, Kubernetes, Git, Linux
""",
    "raj_kumar.pdf": """Raj Kumar
raj.kumar@example.in | +91 98765 43210 | Bengaluru
Experience
Frontend Developer, Initech | Mar 2020 - Present
- Built dashboards in React and TypeScript with GraphQL
- Designed UI components in Figma with the product team
Intern, Hooli | 2019 - 2020
- Wrote Node.js and Express services backed by MongoDB
Projects
Portfolio site built with Next.js, HTML and CSS
Skills
JavaScript, TypeScript, React, Next.js, Node.js, MongoDB, Agile
""",
    "maria_garcia.pdf": """Maria Garcia
maria.garcia@example.com | (555) 123-4567
Professional Experience
Data Scientist, Umbrella Analytics | Aug 2019 - Present
- Trained Machine Learning models with PyTorch and scikit-learn
- Built NLP pipelines in Python using Pandas and NumPy
Data Analyst, Stark Industries | 2017 - 2019
- Created Tableau and Power BI dashboards from SQL data
Education
M.S. Statistics, 2017
""",
}

out = Path(__file__).parent
for name, text in RESUMES.items():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    for line in text.strip().splitlines():
        pdf.cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
    pdf.output(str(out / name))
    print("wrote", out / name)
