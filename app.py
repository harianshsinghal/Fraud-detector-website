from flask import Flask, request, jsonify, render_template, redirect, url_for
import os, json, time, threading
from datetime import datetime

app = Flask(__name__, static_folder="static", template_folder="templates")

db_lock = threading.Lock()

BASE_DIR = os.path.dirname(__file__)
MODEL_PATH = os.path.join(BASE_DIR, "model.pkl")
DB_PATH = os.path.join(BASE_DIR, "applications_db.json")

# Try to load model, but if loading fails, set model=None and fallback to heuristic
model = None
try:
    import joblib
    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
except Exception as e:
    print("Warning: model could not be loaded:", e)
    model = None

# ensure DB exists
def ensure_db():
    with db_lock:
        if not os.path.exists(DB_PATH):
            with open(DB_PATH, "w", encoding="utf-8") as f:
                json.dump([], f)

ensure_db()

def save_application(record):
    # safe atomic-ish write using lock
    with db_lock:
        if not os.path.exists(DB_PATH):
            with open(DB_PATH, "w", encoding="utf-8") as f:
                json.dump([], f)
        
        try:
            with open(DB_PATH, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except Exception:
                    data = []
        except Exception:
            data = []

        data.insert(0, record)
        
        with open(DB_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/application")
def application_page():
    return render_template("application.html")

def calculate_enhanced_risk(income, loan_amount, doc_sim, email, model, name=""):
    # Calculate risk
    risk = 0.0
    factors = []
    recommendation = "Proceed with standard processing."
    
    # SAFE HARBOR: If loan is < 5% of income, deemed safe regardless of model
    if income > 0 and (loan_amount / income) < 0.05:
        risk = 0.01
        factors.append("Safe harbor: Loan amount is very small compared to income.")
        recommendation = "Auto-approve eligible. Loan amount is trivial compared to income."
    elif model is not None:
        try:
            features = [[income, loan_amount]]
            probs = model.predict_proba(features)
            risk = float(probs[0][-1])
        except Exception:
            # heuristic fallback
            risk = min(1.0, (loan_amount / (income + 1)) * (1.0 - doc_sim))
    else:
        risk = min(1.0, (loan_amount / (income + 1)) * (1.0 - doc_sim))

    # OVERRIDE: If loan amount is less than annual income, it shouldn't be "High Risk" (User Feedback)
    if loan_amount < income and risk > 0.5:
            risk = 0.45

    # Enhanced Business Rules for "Training"
    # 0. Name-Email Match (New)
    if name and email:
        # Simple heuristic: check if first name is in email
        first_name = name.split()[0].lower()
        if len(first_name) > 2 and first_name not in email:
            risk = max(risk, 0.6)
            factors.append(f"Email address '{email}' does not contain applicant's first name '{first_name}'.")

    # 1. Email Check
    suspicious_domains = ["tempmail.com", "mailinator.com", "10minutemail.com"]
    if any(d in email for d in suspicious_domains):
        risk = max(risk, 0.85)
        factors.append("Email domain suggests a temporary or disposable address.")
    
    # 2. Income Ratio Check
    if income > 0:
        ratio = loan_amount / income
        if ratio > 4.0:
            risk = max(risk, 0.90)
            factors.append(f"Income to loan ratio is extremely high: {loan_amount} loan vs {income} annual income.")
        elif ratio > 2.0:
            factors.append("Loan amount is significantly large compared to reported income.")
    
    # 3. Document Simulation Check
    if doc_sim < 0.5:
        risk = max(risk, 0.70)
        factors.append("Document authenticity verification failed (simulated).")

    # Explanatory factors (Rule-based for demo)
    if loan_amount > income * 0.5 and income > 0:
            factors.append("Loan amount exceeds 50% of annual income.")
    
    # Only add historical model warning if we didn't override it (risk still > 0.5)
    if risk > 0.6:
        factors.append("High probability of default based on historical model.")
    
    # Generate Recommendation based on final Risk
    if risk > 0.8:
        recommendation = "DECLINE or MANUAL REVIEW. High risk factors identified. Verify income source and identity documents immediately."
    elif risk > 0.5:
        recommendation = "Conditional Approval. Request additional guarantors or collateral. Conduct a phone interview."
    elif risk > 0.2:
            recommendation = "Standard Review. Proceed with credit check and employment verification."
    elif risk <= 0.2 and risk > 0.01:
            recommendation = "Fast-track Approval. Applicant meets safe lending criteria."

    return {
        "risk_score": round(risk, 3),
        "risk_percent": round(risk * 100, 1),
        "factors": list(set(factors)),
        "recommendation": recommendation,
        "flagged": risk > 0.5
    }
@app.route("/dashboard")
def dashboard():
    with db_lock:
        if os.path.exists(DB_PATH):
            with open(DB_PATH, "r", encoding="utf-8") as f:
                try:
                    applications = json.load(f)
                except Exception:
                    applications = []
        else:
            applications = []
    # Convert timestamp (ms) to readable date string
    for a in applications:
        try:
            a["readable_time"] = datetime.fromtimestamp(a["timestamp"] / 1000).strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            a["readable_time"] = "N/A"
    return render_template("dashboard.html", applications=applications)


@app.route("/about")
def about():
    return render_template("about.html")



@app.route("/apply", methods=["POST"])
def apply():
    try:
        # Debug logging
        raw_data = request.get_data()
        
        is_json_request = request.is_json
    
        if is_json_request:
            payload = request.get_json(silent=True) or {}
        else:
            # Fallback to form data
            payload = request.form

        name = payload.get("name", "Unknown")
        email = payload.get("email", "").lower()
        
        try:
            loan_amount = float(payload.get("loan_amount", 0))
        except ValueError:
            return (jsonify({"success":False, "error": "Invalid loan amount"}), 400) if is_json_request else ("Invalid loan amount", 400)

        try:
            income = float(payload.get("income", 0))
        except ValueError:
            return (jsonify({"success":False, "error": "Invalid income"}), 400) if is_json_request else ("Invalid income", 400)
            
        doc_sim = float(payload.get("doc_sim", 0.9))
        avg_key_hold = float(payload.get("avg_key_hold", 0))
        mouse_moves = int(payload.get("mouse_moves", 0))

        # Use shared logic
        result = calculate_enhanced_risk(income, loan_amount, doc_sim, email, model, name)

        record = {
            "timestamp": int(time.time()*1000),
            "name": name,
            "email": email,
            "income": income,
            "loan_amount": loan_amount,
            "doc_sim": doc_sim,
            "avg_key_hold": avg_key_hold,
            "mouse_moves": mouse_moves,
            "risk_score": result["risk_score"],
            "risk_percent": result["risk_percent"],
            "flagged": result["flagged"]
        }
        save_application(record)
        print(f"DEBUG: Saved record: {record}")
        
        if is_json_request:
            return jsonify({
                "success":True, 
                "risk_score": result["risk_score"], 
                "risk_percent": result["risk_percent"], 
                "flagged": result["flagged"],
                "factors": result["factors"],
                "recommendation": result["recommendation"]
            })
        else:
            return render_template('result.html', data=result, now=int(time.time()))
            
    except Exception as e:
        print(f"DEBUG: General error in /apply: {e}")
        if request.is_json:
            return jsonify({"success":False, "error": str(e)}), 400
        else:
            return f"Error processing application: {e}", 400

@app.route("/api/predict_risk", methods=["POST"])
def predict_risk_api():
    try:
        data = request.get_json(force=True)
        income = float(data.get("income", 0))
        loan_amount = float(data.get("loan_amount", 0))
        doc_sim = float(data.get("doc_sim", 0.9))
        email = data.get("email", "").lower()
        name = data.get("name", "")
        
        result = calculate_enhanced_risk(income, loan_amount, doc_sim, email, model, name)

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/applications")
def api_applications():
    with db_lock:
        if os.path.exists(DB_PATH):
            with open(DB_PATH, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except Exception:
                    data = []
        else:
            data = []
    return jsonify(data)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
