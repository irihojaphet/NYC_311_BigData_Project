# Evidence to add before final submission

The code, real-data analysis, model outputs, Tableau-ready CSV, report generator
and tests are complete. The following evidence requires accounts or personal
details and therefore must be added by the student.

- [ ] Copy `project_info.example.json` to `project_info.json`.
- [ ] Add full name and student ID.
- [ ] Add `DATABASE_URL` and run the ETL without `--skip-database`.
- [ ] Screenshot raw and clean PostgreSQL counts.
- [ ] Run the pipeline twice and screenshot unchanged unique counts.
- [ ] Build the four Tableau worksheets using the supplied CSV and guide.
- [ ] Publish Tableau Public and add its link.
- [ ] Add the Tableau screenshot to the submission report if the lecturer requires the literal screenshot.
- [ ] Add a Gemini API key and test the Streamlit assistant.
- [ ] Screenshot one successful question and one unanswerable question.
- [ ] Deploy Streamlit and add its public link.
- [ ] Push the repository to GitHub and add its link.
- [ ] Run `pytest -q` and screenshot the passing output.
- [ ] Rerun `python generate_report.py` after updating `project_info.json`.
- [ ] Read the generated report and confirm all numeric statements match the latest run.
