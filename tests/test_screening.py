from app.screening import screen_job


def test_south_african_junior_job():
    result = screen_job({
        "title": "Junior Python Developer",
        "location": "South Africa"
    })

    assert result["eligibility"] == "eligible"
    assert result["experience_level"] == "junior"


def test_worldwide_internship():
    result = screen_job({
        "title": "Software Engineering Internship",
        "location": "Worldwide"
    })

    assert result["eligibility"] == "eligible"
    assert result["experience_level"] == "internship"


def test_us_only_senior_job():
    result = screen_job({
        "title": "Senior Software Engineer",
        "location": "United States only"
    })

    assert result["eligibility"] == "ineligible"
    assert result["experience_level"] == "senior"


def test_remote_location_needs_review():
    result = screen_job({
        "title": "Python Developer",
        "location": "Remote"
    })

    assert result["eligibility"] == "needs_review"


def test_missing_information_needs_review():
    result = screen_job({
        "title": "Software Developer",
        "location": ""
    })

    assert result["eligibility"] == "needs_review"
    assert result["experience_level"] == "unknown"
