from flask import Flask, render_template, request, send_file
from flask_sqlalchemy import SQLAlchemy
import os
import PyPDF2
from docx import Document
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)

# Database Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///resume.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Upload Folder
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

latest_result = {}


# Database Table
class ResumeAnalysis(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    score = db.Column(db.Integer)

    rating = db.Column(db.String(50))

    matched_skills = db.Column(db.Text)

    missing_skills = db.Column(db.Text)


# PDF Text Extraction
def extract_text(pdf_path):

    try:

        text = ""

        with open(pdf_path, "rb") as file:

            reader = PyPDF2.PdfReader(file)

            for page in reader.pages:

                page_text = page.extract_text()

                if page_text:
                    text += page_text

        return text

    except Exception as e:

        return f"Error reading PDF: {str(e)}"


# DOCX Text Extraction
def extract_docx_text(docx_path):

    try:

        doc = Document(docx_path)

        text = ""

        for paragraph in doc.paragraphs:

            text += paragraph.text + "\n"

        return text

    except Exception as e:

        return f"Error reading DOCX: {str(e)}"


# PDF Report Generator
def create_pdf_report(
    percentage,
    rating,
    matched,
    missing,
    suggested_skills
):

    report_path = "reports/analysis_report.pdf"

    doc = SimpleDocTemplate(report_path)

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph(
            "AI Resume Analysis Report",
            styles["Title"]
        )
    )

    content.append(Spacer(1, 12))

    content.append(
        Paragraph(
            f"Resume Score: {percentage}/100",
            styles["Normal"]
        )
    )

    content.append(
        Paragraph(
            f"Status: {rating}",
            styles["Normal"]
        )
    )

    content.append(Spacer(1, 12))

    content.append(
        Paragraph(
            "Matched Skills",
            styles["Heading2"]
        )
    )

    for skill in matched:

        content.append(
            Paragraph(skill, styles["Normal"])
        )

    content.append(Spacer(1, 12))

    content.append(
        Paragraph(
            "Missing Skills",
            styles["Heading2"]
        )
    )

    for skill in missing:

        content.append(
            Paragraph(skill, styles["Normal"])
        )

    content.append(Spacer(1, 12))

    content.append(
        Paragraph(
            "Suggested Skills",
            styles["Heading2"]
        )
    )

    for skill in suggested_skills:

        content.append(
            Paragraph(skill, styles["Normal"])
        )

    doc.build(content)

    return report_path


# Home Page
@app.route('/')
def home():

    return render_template("index.html")


# Analyze Resume
@app.route('/analyze', methods=['POST'])
def analyze():

    global latest_result

    resume = request.files['resume']

    file_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        resume.filename
    )

    resume.save(file_path)

    file_extension = os.path.splitext(
        resume.filename
    )[1].lower()

    # PDF
    if file_extension == ".pdf":

        resume_text = extract_text(file_path)

    # DOCX
    elif file_extension == ".docx":

        resume_text = extract_docx_text(file_path)

    else:

        return "Only PDF and DOCX files are supported."

    job_role = request.form['job_role']

    # Role Skills
    if job_role == "python":

        required_skills = [
            "python",
            "flask",
            "sql",
            "git",
            "aws"
        ]

    elif job_role == "web":

        required_skills = [
            "html",
            "css",
            "javascript",
            "bootstrap"
        ]

    elif job_role == "data":

        required_skills = [
            "python",
            "sql",
            "excel",
            "pandas",
            "power bi"
        ]

    else:

        required_skills = []

    matched = []
    missing = []

    for skill in required_skills:

        if skill.lower() in resume_text.lower():

            matched.append(skill)

        else:

            missing.append(skill)

    if len(required_skills) > 0:

        percentage = (
            len(matched) /
            len(required_skills)
        ) * 100

    else:

        percentage = 0

    # Rating
    if percentage >= 90:

        rating = "Excellent"

    elif percentage >= 70:

        rating = "Good"

    elif percentage >= 50:

        rating = "Average"

    else:

        rating = "Needs Improvement"

    suggested_skills = missing

    latest_result = {

        "percentage": round(percentage),
        "rating": rating,
        "matched": matched,
        "missing": missing,
        "suggested_skills": suggested_skills
    }

    # Save To Database
    new_record = ResumeAnalysis(

        score=round(percentage),

        rating=rating,

        matched_skills=", ".join(matched),

        missing_skills=", ".join(missing)

    )

    db.session.add(new_record)

    db.session.commit()

    return render_template(
        "result.html",
        percentage=round(percentage),
        rating=rating,
        matched=matched,
        missing=missing,
        suggested_skills=suggested_skills,
        resume_text=resume_text
    )


# Download Report
@app.route('/download-report')
def download_report():

    report_path = create_pdf_report(

        latest_result["percentage"],
        latest_result["rating"],
        latest_result["matched"],
        latest_result["missing"],
        latest_result["suggested_skills"]

    )

    return send_file(
        report_path,
        as_attachment=True
    )


# History Page
@app.route('/history')
def history():

    records = ResumeAnalysis.query.all()

    return render_template(
        "history.html",
        records=records
    )

@app.route('/dashboard')
def dashboard():

    records = ResumeAnalysis.query.all()

    total_resumes = len(records)

    if total_resumes > 0:

        scores = [record.score for record in records]

        average_score = round(sum(scores) / total_resumes)

        highest_score = max(scores)

        lowest_score = min(scores)

    else:

        average_score = 0
        highest_score = 0
        lowest_score = 0

    return render_template(
        "dashboard.html",
        total_resumes=total_resumes,
        average_score=average_score,
        highest_score=highest_score,
        lowest_score=lowest_score
    )

if __name__ == "__main__":

    with app.app_context():
        db.create_all()

    app.run(debug=True)