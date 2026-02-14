HGHS AI Fraud Detection - Demo Prototype
========================================

This is a demo end-to-end mock prototype for "AI + Rule-Based Analytics for detecting fraudulent education loan applications".

### Key Features
- **Rule-Based Risk Assessment**:
  - **Income Verification**: Flags high income-to-loan ratios.
  - **Safe Harbor**: Small loans (<5% of income) are auto-approved.
  - **Identity Consistency**: Checks if the applicant's name matches their email address.
- **Modern UI**: A clean, responsive interface consisting of:
  - **Home**: Landing page with a "Fast. Accurate. Responsible." hero section.
  - **Apply**: A simplified loan application form (no intrusive behavioral tracking).
  - **Dashboard**: Live view of submitted applications and their risk status.
  - **About**: Project information and contact details.

### Technical Stack
- **Backend**: Flask (Python)
- **ML/Logic**: `scikit-learn` (RandomForest) + Custom Business Rules
- **Frontend**: HTML5, CSS3 (Custom "Fintech" Theme), JavaScript

### How to run locally:
1. **Prerequisites**: Python 3.8+ installed.
2. **Setup**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Run**:
   ```bash
   python app.py
   ```
4. **Access**: Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

### Contact
For questions, reach out to `harianshsinghal389@gmail.com`.

---
*Note: This prototype uses synthetic data and heuristic rules for demonstration purposes.*