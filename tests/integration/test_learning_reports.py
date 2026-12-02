"""
Integration tests for Learning Academy, PDF Generation, and CSV Export
"""

from services.learning_service import LearningService
from services.report_service import ReportService
from services.employee_service import EmployeeService
from services.performance_service import PerformanceService
from services.recruitment_service import RecruitmentService


def test_learning_course_enrollment_workflow():
    courses = LearningService.get_all_courses()
    assert len(courses) > 0

    test_course_id = courses[0]["id"]
    test_user_id = 1

    # Enroll user
    enrollment = LearningService.enroll_user(test_user_id, test_course_id)
    assert enrollment["id"] is not None

    # Update progress
    updated = LearningService.update_progress(enrollment["id"], 100)
    assert updated is True

    # Verify enrollment list
    user_courses = LearningService.get_user_enrollments(test_user_id)
    assert any(uc["course_id"] == test_course_id and uc["status"] == "COMPLETED" for uc in user_courses)


def test_report_generation_pdf_and_csv():
    employees = EmployeeService.get_all_employees()
    reviews = PerformanceService.get_all_reviews()
    apps = RecruitmentService.get_applications()

    # 1. Talent PDF Report
    pdf_bytes = ReportService.generate_talent_summary_pdf(employees)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    assert pdf_bytes.startswith(b"%PDF-")

    # 2. Performance & Recruitment PDF Report
    perf_pdf = ReportService.generate_performance_recruitment_pdf(reviews, apps)
    assert isinstance(perf_pdf, bytes)
    assert len(perf_pdf) > 500
    assert perf_pdf.startswith(b"%PDF-")

    # 3. CSV Export
    csv_str = ReportService.export_csv(employees)
    assert isinstance(csv_str, str)
    assert "employee_code" in csv_str

    # 4. Personal Career PDF Report
    personal_pdf = ReportService.generate_personal_career_pdf(
        {"full_name": "John Doe", "role": "Employee", "email": "john.doe@talentsphere.local"},
        [{"label": "Employee Code", "value": "EMP-1001"}],
        goals=[{"title": "Automate CI/CD", "status": "In Progress", "progress_percentage": 50, "target_date": "2026-12-31"}],
        reviews=[{"review_cycle": "Q4 2026", "overall_score": 4.5, "manager_feedback": "Strong delivery", "areas_for_improvement": "System design"}]
    )
    assert isinstance(personal_pdf, bytes)
    assert len(personal_pdf) > 500
    assert personal_pdf.startswith(b"%PDF-")

    # 5. Empty list safety for Performance & Recruitment PDF
    empty_perf_pdf = ReportService.generate_performance_recruitment_pdf([], [])
    assert empty_perf_pdf.startswith(b"%PDF-")

    # 6. ATS Resume Studio PDF Builder
    resume_pdf = ReportService.generate_ats_resume_pdf({
        "full_name": "John Doe",
        "headline": "Senior Backend Engineer",
        "email": "john.doe@talentsphere.local",
        "summary": "Experienced Python & cloud architect.",
        "skills": "Python, FastAPI, Docker, Kubernetes",
        "experience": "Architected scalable APIs\nAutomated CI/CD pipelines",
        "education": "B.Tech Computer Science",
        "certifications": "AWS Solutions Architect"
    })
    assert isinstance(resume_pdf, bytes)
    assert len(resume_pdf) > 500
    assert resume_pdf.startswith(b"%PDF-")
