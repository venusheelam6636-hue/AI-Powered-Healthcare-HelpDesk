from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify

import sqlite3
import joblib
import pandas as pd
import random
import markdown
import os
import pdfplumber
import pytesseract
import fitz
import platform

if platform.system() == "Windows":
    pytesseract.pytesseract.tesseract_cmd = (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )
else:
    pytesseract.pytesseract.tesseract_cmd = "/usr/bin/tesseract"
from PIL import Image
from io import BytesIO
from groq import Groq
from datetime import datetime
from config import GROQ_API_KEY
from report_config import REPORT_GROQ_API_KEY

# ==============================
# Flask App
# ==============================

app = Flask(__name__)

# ==============================
# Secret Key
# ==============================

app.secret_key = os.environ.get("SECRET_KEY")
# ==============================
# DATABASE PATH
# ==============================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "healthcare.db")

# ==============================
# Upload Folder
# ==============================

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# ==============================
# DATABASE INITIALIZATION
# ==============================

def init_database():
    """Create the account and appointment tables without deleting existing data."""
    conn = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fullname TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS doctors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                specialty TEXT NOT NULL,
                qualification TEXT,
                experience INTEGER,
                availability TEXT,
                consultation_fee REAL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (doctor_id) REFERENCES doctors(id)
            )
        """)

        # Add clearly labelled demo records only when the doctors table is empty.
        cursor.execute("SELECT COUNT(*) FROM doctors")
        if cursor.fetchone()[0] == 0:
            sample_doctors = [
                ("Dr. NARENDER", "Endocrinologist", "MBBS, MD", 8, "Monday - Saturday", 500),
                ("Dr. RAJU", "Cardiologist", "MBBS, MD", 10, "Monday - Friday", 600),
                ("Dr. SURESH", "Dermatologist", "MBBS, MD", 6, "Monday - Saturday", 400),
                ("Dr. THARUN", "Gastroenterologist", "MBBS, MD", 9, "Monday - Friday", 500),
                ("Dr. ARUNA", "Neurologist", "MBBS, DM", 8, "Monday - Saturday", 600),
                ("Dr. SHIVA", "Orthopedist", "MBBS, MS", 7, "Monday - Friday", 500),
                ("Dr. SAI", "Nephrologist", "MBBS, MD", 8, "Monday - Saturday", 500),
                ("Dr. GOPINATH", "Pulmonologist", "MBBS, MD", 7, "Monday - Friday", 500),
                ("Dr. YESHWANTH SAI", "Hematologist", "MBBS, MD", 6, "Monday - Saturday", 500),
                ("Dr. KIRAN", "General Physician", "MBBS", 5, "Monday - Saturday", 300)
            ]
            cursor.executemany("""
                INSERT INTO doctors
                (name, specialty, qualification, experience, availability, consultation_fee)
                VALUES (?, ?, ?, ?, ?, ?)
            """, sample_doctors)

        conn.commit()
        print("Database initialized:", DATABASE_PATH)

    except Exception as e:
        conn.rollback()
        print("Database Initialization Error:", str(e))
        raise

    finally:
        conn.close()

# ==============================
# Groq Clients
# ==============================

# AI Chatbot
client = Groq(
    api_key=GROQ_API_KEY
)

# AI Lab Report Analyzer
report_client = Groq(
    api_key=REPORT_GROQ_API_KEY
)

# ==============================
# Load AI Model
# ==============================

model = joblib.load("model/disease_model.pkl")
mlb = joblib.load("model/mlb.pkl")

# ==============================
# Load CSV Datasets
# ==============================

description_df = pd.read_csv("dataset/symptom_Description.csv")
precaution_df = pd.read_csv("dataset/symptom_precaution.csv")
medication_df = pd.read_csv("dataset/medications.csv")
diet_df = pd.read_csv("dataset/diets.csv")
workout_df = pd.read_csv("dataset/workout.csv")
health_tips_df = pd.read_csv("dataset/health_tips.csv")

# ==============================
# Home
# ==============================

@app.route("/")
def home():
    return render_template("index.html")

# ==============================
# Login
# ==============================
@app.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cursor.fetchone()
        conn.close()

        if user:

            session["user_id"] = user[0]
            session["fullname"] = user[1]
            session["email"] = user[2]

            return redirect(url_for("dashboard"))

        else:
            error = "Invalid Email or Password"

    return render_template("login.html", error=error)

# ==============================
# Register
# ==============================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form["fullname"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users(fullname,email,password) VALUES(?,?,?)",
            (fullname, email, password)
        )

        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("register.html")
# ==============================
# Dashboard
# ==============================

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    random_tip = health_tips_df.sample(1).iloc[0]

    return render_template(
        "dashboard.html",
        fullname=session["fullname"],
        tip=random_tip["Tip"],
        category=random_tip["Category"]
    )


# ==============================
# BMI CALCULATOR
# ==============================

@app.route("/bmi", methods=["GET", "POST"])
def bmi():

    # Check login
    if "user_id" not in session:
        return redirect(url_for("login"))

    bmi_value = None
    category = None
    message = None
    ai_advice = None

    if request.method == "POST":

        try:
            weight = float(request.form["weight"])
            height_cm = float(request.form["height"])

            # Validate input
            if weight <= 0 or height_cm <= 0:
                return "Weight and height must be greater than 0."

            # Convert height to meters
            height_m = height_cm / 100

            # Calculate BMI
            bmi_value = round(weight / (height_m * height_m), 2)

            # Determine BMI category
            if bmi_value < 18.5:
                category = "Underweight"
                message = "Your BMI is below the normal range."

            elif bmi_value < 25:
                category = "Normal Weight"
                message = "Your BMI is within the normal range."

            elif bmi_value < 30:
                category = "Overweight"
                message = "Your BMI is above the normal range."

            else:
                category = "Obesity"
                message = "Your BMI is in the obesity range."

            # ==============================
            # AI BMI RECOMMENDATIONS
            # ==============================

            prompt = f"""
You are an AI health and wellness assistant.

BMI: {bmi_value}
BMI Category: {category}

Create simple and practical health recommendations.

IMPORTANT RULES:
- Do not diagnose any disease.
- Do not prescribe medicines or supplements.
- Do not give extreme diet or weight-loss advice.
- Use simple English.
- Keep the response concise.
- Mention that BMI is only a general screening measure.

Return the response in this structure:

### BMI Assessment

Your BMI is **{bmi_value}**, which falls into the **{category}** category.

### Nutrition
- Give 2 practical recommendations.

### Physical Activity
- Give 2 practical recommendations.

### Lifestyle
- Give 2 practical recommendations.

### Your Goal
Give one short health goal.

### Important Note
BMI is a general screening measure and is not a medical diagnosis.
"""

            response = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful healthcare AI assistant."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            ai_advice = markdown.markdown(
                response.choices[0].message.content,
                extensions=["extra"]
            )

        except ValueError:
            message = "Please enter valid numeric weight and height."
        except Exception as e:
            print("BMI AI Error:", e)
            ai_advice = "AI recommendations are currently unavailable."

    return render_template(
        "bmi.html",
        fullname=session["fullname"],
        bmi=bmi_value,
        category=category,
        message=message,
        ai_advice=ai_advice
    )

    

# ==============================
# ANALYSIS
# ==============================

@app.route("/analysis")
def analysis():

    if "user_id" not in session:
        return redirect(url_for("login"))

    symptoms = sorted(mlb.classes_.tolist())

    return render_template(
        "analysis.html",
        symptoms=symptoms,
        fullname=session["fullname"]
    )


# ==============================
# DISEASE PREDICTION
# ==============================

@app.route("/predict", methods=["POST"])
def predict():

    if "user_id" not in session:
        return redirect(url_for("login"))

    selected_symptoms = request.form.getlist("symptoms")

    if not selected_symptoms:
        return "Please select at least one symptom."

    selected_symptoms = list(dict.fromkeys(selected_symptoms))

    # ==============================
    # Convert Symptoms
    # ==============================

    input_vector = mlb.transform([selected_symptoms])

    prediction = model.predict(input_vector)[0]

    # ==============================
    # Doctor Recommendation
    # ==============================

    # This is a preliminary specialty suggestion based on the model label.
    # It is not a medical diagnosis or a substitute for clinical assessment.
    disease_name = str(prediction).strip().lower()

    doctor_specialty = "General Physician"

    if any(word in disease_name for word in [
        "diabetes", "hypoglycemia", "hyperglycemia", "hypothyroidism",
        "hyperthyroidism", "thyroid"
    ]):
        doctor_specialty = "Endocrinologist"

    elif any(word in disease_name for word in [
        "heart", "cardiac", "hypertension", "blood pressure"
    ]):
        doctor_specialty = "Cardiologist"

    elif any(word in disease_name for word in [
        "skin", "acne", "eczema", "psoriasis", "fungal infection",
        "impetigo", "chicken pox"
    ]):
        doctor_specialty = "Dermatologist"

    elif any(word in disease_name for word in [
        "stomach", "gastric", "ulcer", "gerd", "gastro",
        "gastroenteritis", "hepatitis", "jaundice", "cholestasis"
    ]):
        doctor_specialty = "Gastroenterologist"

    elif any(word in disease_name for word in [
        "brain", "migraine", "paralysis", "nerve", "vertigo"
    ]):
        doctor_specialty = "Neurologist"

    elif any(word in disease_name for word in [
        "arthritis", "joint", "bone", "spondylosis", "osteoarthritis"
    ]):
        doctor_specialty = "Orthopedist"

    elif any(word in disease_name for word in [
        "kidney", "urinary", "urinary tract", "nephritis"
    ]):
        doctor_specialty = "Nephrologist"

    elif any(word in disease_name for word in [
        "asthma", "pneumonia", "tuberculosis", "bronchitis"
    ]):
        doctor_specialty = "Pulmonologist"

    elif any(word in disease_name for word in [
        "anemia", "anaemia", "blood disorder"
    ]):
        doctor_specialty = "Hematologist"

    elif any(word in disease_name for word in [
        "dengue", "malaria", "typhoid", "viral fever", "common cold",
        "influenza", "infection"
    ]):
        doctor_specialty = "General Physician"

    probabilities = model.predict_proba(input_vector)[0]
    diseases = model.classes_

    results = list(zip(diseases, probabilities))
    results.sort(key=lambda x: x[1], reverse=True)

    top3 = results[:3]

    warning = None

    if len(selected_symptoms) < 3:
        warning = "Prediction is based on a small number of symptoms. It may be less accurate."

    # ==============================
    # Description
    # ==============================

    description = "Description not available."

    row = description_df[
        description_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        description = row.iloc[0]["Description"]

    # ==============================
    # Precautions
    # ==============================

    precautions = []

    row = precaution_df[
        precaution_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:

        for col in [
            "Precaution_1",
            "Precaution_2",
            "Precaution_3",
            "Precaution_4"
        ]:

            value = row.iloc[0][col]

            if pd.notna(value):
                precautions.append(value)

    # ==============================
    # Medication
    # ==============================

    medication = "Medication information is not available. Consult a qualified doctor."

    row = medication_df[
        medication_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        medication = row.iloc[0]["Medication"]

    # ==============================
    # Diet
    # ==============================

    diet = "No diet recommendation available."

    row = diet_df[
        diet_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        diet = row.iloc[0]["Diet"]

    # ==============================
    # Workout
    # ==============================

    workout = "No workout recommendation available."

    row = workout_df[
        workout_df["Disease"].astype(str).str.strip().str.lower()
        ==
        prediction.strip().lower()
    ]

    if not row.empty:
        workout = row.iloc[0]["Workout"]

    # ==============================
    # Save Prediction History
    # ==============================

    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO history
        (user_id, disease, symptoms, confidence, prediction_date)
        VALUES (?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        prediction,
        ", ".join(selected_symptoms),
        round(top3[0][1] * 100, 2),
        current_time
    ))

    conn.commit()
    conn.close()

    # ==============================
    # Show Result
    # ==============================

    return render_template(
        "result.html",
        disease=prediction,
        description=description,
        precautions=precautions,
        medication=medication,
        diet=diet,
        workout=workout,
        top3=top3,
        warning=warning,
        symptom_count=len(selected_symptoms),
        doctor_specialty=doctor_specialty
    )
# ==============================
# History
# ==============================

@app.route("/history")
def history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            disease,
            symptoms,
            confidence,
            prediction_date
        FROM history
        WHERE user_id = ?
        ORDER BY prediction_date DESC
    """, (session["user_id"],))

    history_data = cursor.fetchall()

    conn.close()

    return render_template(
        "history.html",
        history=history_data,
        fullname=session["fullname"]
    )


# ==============================
# Health Tips
# ==============================

@app.route("/healthtips")
def healthtips():

    if "user_id" not in session:
        return redirect(url_for("login"))

    tips = health_tips_df.to_dict(orient="records")

    return render_template(
        "health_tips.html",
        tips=tips,
        fullname=session["fullname"]
    )


# ==============================
# Profile
# ==============================

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "profile.html",
        fullname=session["fullname"],
        email=session["email"]
    )

# ==============================
# AI HEALTH ASSISTANT PAGE
# ==============================

@app.route("/chatbot")
def chatbot():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "chatbot.html",
        fullname=session["fullname"]
    )


# ==============================
# TEST AVAILABLE AI MODELS
# Optional - keep for testing
# ==============================

@app.route("/test_models")
def test_models():

    if "user_id" not in session:
        return redirect(url_for("login"))

    try:

        models = client.models.list()

        output = ""

        for model in models:
            output += model.name + "<br>"

        return output
    except Exception as e:
        print("Model Testing Error:", e)
        return "Unable to fetch AI models. Please check your API connection."


# ==============================
# ASK AI
# ==============================

@app.route("/ask_ai", methods=["POST"])
def ask_ai():

    # ==============================
    # CHECK LOGIN
    # ==============================

    if "user_id" not in session:

        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]


    # ==============================
    # GET QUESTION
    # ==============================

    question = request.form.get(
        "question",
        ""
    ).strip()


    if not question:

        return jsonify({
            "error": "Please enter a question"
        }), 400


    # ==============================
    # GET CONVERSATION ID
    # ==============================

    conversation_id = request.form.get(
        "conversation_id",
        ""
    ).strip()


    # ==============================
    # DATABASE CONNECTION
    # ==============================

    conn = sqlite3.connect(DATABASE_PATH)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()


    try:

        # =====================================
        # CREATE NEW CONVERSATION
        # =====================================

        if not conversation_id:

            # Use first question as title
            title = question[:40]

            if len(question) > 40:
                title += "..."


            cursor.execute("""
                INSERT INTO conversations
                (
                    user_id,
                    title
                )
                VALUES (?, ?)
            """, (
                user_id,
                title
            ))


            conversation_id = cursor.lastrowid


        # =====================================
        # USE EXISTING CONVERSATION
        # =====================================

        else:

            try:

                conversation_id = int(
                    conversation_id
                )
            except ValueError:
                return jsonify({
                "error": "Invalid conversation"
            }), 400


            # Security check
            # Make sure conversation belongs
            # to the currently logged-in user

            cursor.execute("""
                SELECT id
                FROM conversations
                WHERE id = ?
                AND user_id = ?
            """, (
                conversation_id,
                user_id
            ))


            conversation = cursor.fetchone()


            if not conversation:

                return jsonify({
                    "error": "Conversation not found"
                }), 404


        # =====================================
        # SAVE USER MESSAGE
        # =====================================

        cursor.execute("""
            INSERT INTO messages
            (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            "user",
            question
        ))


        conn.commit()


        # =====================================
        # GET CONVERSATION HISTORY
        # =====================================

        cursor.execute("""
            SELECT
                role,
                content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (
            conversation_id,
        ))


        previous_messages = cursor.fetchall()


        # =====================================
        # AI SYSTEM PROMPT
        # =====================================

        system_prompt = """
You are an AI Healthcare Assistant for a professional healthcare platform.

Follow these rules carefully:

- Answer ONLY healthcare and health-related questions.
- Use simple, clear, easy-to-understand English.
- Do not diagnose diseases with certainty.
- Do not claim to replace a doctor or medical professional.
- Do not prescribe prescription medication.
- For simple questions, give 3 to 5 useful points.
- For detailed questions, give a well-structured answer with approximately 6 to 10 useful points.
- Never write one large, difficult paragraph.
- Use short headings and bullet points when appropriate.
- Use Markdown formatting.
- Use **bold text** only for important information.
- Give practical and safe general guidance.
- If symptoms may be serious, severe, sudden, or life-threatening, clearly advise the user to seek urgent medical attention.
- If the question is not healthcare-related, politely explain that you can only help with healthcare-related questions.
- Keep responses professional, clean, concise, and easy to read.
"""


        # =====================================
        # PREPARE MESSAGES FOR AI
        # =====================================

        messages_for_ai = [

            {
                "role": "system",
                "content": system_prompt
            }

        ]


        # Add complete conversation history

        for message in previous_messages:

            role = message["role"]


            # Convert database role if needed

            if role == "ai":
                role = "assistant"


            # Only allow valid API roles

            if role not in [
                "user",
                "assistant"
            ]:
                continue


            messages_for_ai.append({

                "role": role,

                "content": message["content"]

            })


        # =====================================
        # CALL AI MODEL
        # =====================================

        response = client.chat.completions.create(

            model="openai/gpt-oss-20b",

            messages=messages_for_ai

        )

        # =====================================
        # GET AI RESPONSE
        # =====================================

        ai_response = (
            response
            .choices[0]
            .message
            .content
        )

        if not ai_response or not ai_response.strip():
            raise Exception("AI returned an empty response")


        # =====================================
        # SAVE AI RESPONSE
        # =====================================

        cursor.execute("""
            INSERT INTO messages
            (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
        """, (
            conversation_id,
            "assistant",
            ai_response
        ))

        conn.commit()


        # =====================================
        # CONVERT MARKDOWN TO HTML
        # =====================================

        answer = markdown.markdown(
            ai_response,
            extensions=[
                "extra",
                "nl2br"
            ]
        )


        # =====================================
        # RETURN RESPONSE
        # =====================================

        return jsonify({
            "conversation_id": conversation_id,
            "answer": answer
        })


    except Exception as e:

        conn.rollback()

        print("AI Error:", str(e))

        return jsonify({
            "error": "Unable to get an AI response. Please try again."
        }), 500


    finally:

        conn.close()


# ==============================
# GET RECENT CONVERSATIONS
# ==============================

@app.route("/get_conversations")
def get_conversations():

    # ==============================
    # CHECK LOGIN
    # ==============================

    if "user_id" not in session:

        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]


    # ==============================
    # DATABASE CONNECTION
    # ==============================

    conn = sqlite3.connect(DATABASE_PATH)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()


    try:

        # Get all conversations
        # belonging to current user

        cursor.execute("""
            SELECT
                id,
                title,
                created_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY id DESC
        """, (
            user_id,
        ))


        conversations = cursor.fetchall()


        conversation_list = []


        for conversation in conversations:

            conversation_list.append({

                "id":
                conversation["id"],

                "title":
                conversation["title"],

                "created_at":
                conversation["created_at"]

            })


        return jsonify({

            "conversations":
            conversation_list

        })


    except Exception as e:

        print(
            "Conversation List Error:",
            str(e)
        )


        return jsonify({

            "error":
            "Unable to load conversations."

        }), 500


    finally:

        conn.close()



# ==============================
# GET ONE CONVERSATION
# ==============================

@app.route(
    "/get_conversation/<int:conversation_id>"
)
def get_conversation(conversation_id):


    # ==============================
    # CHECK LOGIN
    # ==============================

    if "user_id" not in session:

        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]


    # ==============================
    # DATABASE CONNECTION
    # ==============================

    conn = sqlite3.connect(DATABASE_PATH)

    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()


    try:

        # =====================================
        # VERIFY CONVERSATION OWNERSHIP
        # =====================================

        cursor.execute("""
            SELECT
                id,
                title
            FROM conversations
            WHERE id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))


        conversation = cursor.fetchone()


        if not conversation:

            return jsonify({

                "error":
                "Conversation not found"

            }), 404


        # =====================================
        # GET ALL MESSAGES
        # =====================================

        cursor.execute("""
            SELECT
                id,
                role,
                content,
                created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
        """, (
            conversation_id,
        ))


        messages = cursor.fetchall()


        message_list = []


        for message in messages:

            message_list.append({

                "id":
                message["id"],

                "role":
                message["role"],

                "content":
                message["content"],

                "created_at":
                message["created_at"]

            })


        # =====================================
        # RETURN CONVERSATION
        # =====================================

        return jsonify({

            "conversation_id":
            conversation["id"],

            "title":
            conversation["title"],

            "messages":
            message_list

        })


    except Exception as e:

        print(
            "Conversation Error:",
            str(e)
        )


        return jsonify({

            "error":
            "Unable to load conversation."

        }), 500


    finally:

        conn.close()
    # ==============================
# Chat History
# ==============================

@app.route("/chat_history")
def chat_history():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()

    cursor.execute("""
        SELECT question, answer, chat_date
        FROM chat_history
        WHERE user_id = ?
        ORDER BY chat_date DESC
    """, (session["user_id"],))

    chats = cursor.fetchall()

    conn.close()

    return render_template(
        "chat_history.html",
        chats=chats,
        fullname=session["fullname"]
    )
# ==============================
# Lab Report Analyzer Page
# ==============================

@app.route("/report_analyzer")
def report_analyzer():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template(
        "report_analyzer.html",
        fullname=session["fullname"]
    )


# ==============================
# ANALYZE REPORT
# ==============================

@app.route("/analyze_report", methods=["POST"])
def analyze_report():

    if "user_id" not in session:
        return redirect(url_for("login"))

    # Check uploaded file
    if "report" not in request.files:
        return "No file uploaded."

    file = request.files["report"]

    if file.filename == "":
        return "Please select a PDF file."

    # Secure filename
    from werkzeug.utils import secure_filename

    filename = secure_filename(file.filename)

    # Allow only PDF files
    if not filename.lower().endswith(".pdf"):
        return "Only PDF files are allowed."

    # Save uploaded PDF
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    try:
        file.save(filepath)

        # ==============================
        # EXTRACT PDF TEXT
        # ==============================

        extracted_text = ""

        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()

                if page_text:
                    extracted_text += page_text + "\n"

        # ==============================
        # OCR FOR SCANNED PDF
        # ==============================

        if not extracted_text.strip():

            print("Scanned PDF detected. Starting OCR...")

            pdf_document = fitz.open(filepath)

            try:
                for page_number in range(len(pdf_document)):

                    page = pdf_document.load_page(page_number)

                    pix = page.get_pixmap(
                        matrix=fitz.Matrix(2, 2),
                        alpha=False
                    )

                    image = Image.open(
                        BytesIO(pix.tobytes("png"))
                    )

                    page_text = pytesseract.image_to_string(
                        image,
                        lang="eng"
                    )

                    extracted_text += page_text + "\n"

            finally:
                pdf_document.close()

        print("Extracted text length:", len(extracted_text))

        if len(extracted_text.strip()) < 20:
            return "Not enough readable text was found in the report."

        # ==============================
        # AI PROMPT
        # ==============================

        prompt = f"""
You are an experienced medical AI assistant.

Analyze the following laboratory report.

Rules:
- Explain in simple English.
- Mention whether each important value is Normal, High, or Low.
- Explain what it could mean.
- Give 4-6 health recommendations.
- Use headings and bullet points.
- Do not use difficult medical terms.
- Mention that this is not a medical diagnosis.
- Do not invent values or reference ranges.
- If a reference range is missing, clearly say so.

Lab Report:

{extracted_text}
"""

        # ==============================
        # CALL AI MODEL
        # ==============================

        response = report_client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful medical AI."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        # ==============================
        # GET AI RESPONSE
        # ==============================

        ai_text = response.choices[0].message.content

        if not ai_text or not ai_text.strip():
            return "AI could not generate an analysis. Please try again."

        analysis = markdown.markdown(
            ai_text,
            extensions=["extra"]
        )

        # ==============================
        # SHOW RESULT
        # ==============================

        return render_template(
            "report_analyzer.html",
            analysis=analysis,
            error=None,
            fullname=session["fullname"]
        )

    except Exception as e:

        print("Lab Report Analyzer Error:", str(e))

        return render_template(
            "report_analyzer.html",
            analysis=None,
            error="Unable to analyze the report. Please try again.",
            fullname=session["fullname"]
        ), 500

# ==============================
# Logout
# ==============================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))

# ==============================
# DELETE CHAT CONVERSATION
# ==============================

@app.route("/delete_conversation/<int:conversation_id>", methods=["DELETE"])
def delete_conversation(conversation_id):

    # Check login
    if "user_id" not in session:
        return jsonify({
            "error": "Please login first"
        }), 401


    user_id = session["user_id"]

    conn = sqlite3.connect(DATABASE_PATH)

    cursor = conn.cursor()


    try:

        # =====================================
        # SECURITY CHECK
        # Make sure the conversation belongs
        # to the currently logged-in user
        # =====================================

        cursor.execute("""
            SELECT id
            FROM conversations
            WHERE id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))

        conversation = cursor.fetchone()


        if not conversation:

            return jsonify({
                "error": "Conversation not found"
            }), 404


        # =====================================
        # DELETE ALL MESSAGES FIRST
        # =====================================

        cursor.execute("""
            DELETE FROM messages
            WHERE conversation_id = ?
        """, (
            conversation_id,
        ))


        # =====================================
        # DELETE CONVERSATION
        # =====================================

        cursor.execute("""
            DELETE FROM conversations
            WHERE id = ?
            AND user_id = ?
        """, (
            conversation_id,
            user_id
        ))


        conn.commit()


        return jsonify({
            "success": True,
            "message": "Chat deleted successfully"
        })


    except Exception as e:

        conn.rollback()

        print("Delete Chat Error:", str(e))

        return jsonify({
    "error": "Unable to delete the conversation. Please try again."
    }), 500

    finally:

        conn.close()
# ==========================================
# DOCTOR DATABASE AND DOCTOR LIST
# ==========================================

@app.route("/doctors")
def doctors():

    # Check login
    if "user_id" not in session:
        return redirect(url_for("login"))

    specialty = request.args.get("specialty", "").strip()

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    try:

        cursor = conn.cursor()

        # Filter doctors by specialty
        if specialty:

            cursor.execute("""
                SELECT * FROM doctors
                WHERE LOWER(specialty) = LOWER(?)
                ORDER BY name
            """, (specialty,))

        else:

            cursor.execute("""
                SELECT * FROM doctors
                ORDER BY specialty, name
            """)

        doctor_list = cursor.fetchall()

        return render_template(
            "doctors.html",
            doctors=doctor_list,
            specialty=specialty
        )

    except Exception as e:

        conn.rollback()

        print("Doctors Page Error:", str(e))

        return "Unable to load doctors. Please try again.", 500

    finally:

        conn.close()

# ==========================================
# BOOK DOCTOR APPOINTMENT
# ==========================================

@app.route("/book_appointment/<int:doctor_id>", methods=["GET", "POST"])
def book_appointment(doctor_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    now_date = datetime.now().strftime("%Y-%m-%d")

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()

        # Get doctor details
        cursor.execute(
            "SELECT * FROM doctors WHERE id = ?",
            (doctor_id,)
        )

        doctor = cursor.fetchone()

        if not doctor:
            return "Doctor not found.", 404

        # Handle appointment form
        if request.method == "POST":

            appointment_date = request.form.get("appointment_date")
            appointment_time = request.form.get("appointment_time")

            # Check empty fields
            if not appointment_date or not appointment_time:
                return render_template(
                    "book_appointment.html",
                    doctor=doctor,
                    error="Please select an appointment date and time.",
                    fullname=session["fullname"],
                    now_date=now_date
                )

            # Validate appointment date
            try:
                selected_date = datetime.strptime(
                    appointment_date, "%Y-%m-%d"
                ).date()

                today = datetime.now().date()

                if selected_date < today:
                    return render_template(
                        "book_appointment.html",
                        doctor=doctor,
                        error="Please select today or a future date.",
                        fullname=session["fullname"],
                        now_date=now_date
                    )

            except (ValueError, TypeError):
                return render_template(
                    "book_appointment.html",
                    doctor=doctor,
                    error="Invalid appointment date.",
                    fullname=session["fullname"],
                    now_date=now_date
                )

            # Validate appointment time
            allowed_times = [
                "09:00", "10:00", "11:00", "12:00",
                "14:00", "15:00", "16:00", "17:00"
            ]

            if appointment_time not in allowed_times:
                return render_template(
                    "book_appointment.html",
                    doctor=doctor,
                    error="Please select a valid appointment time.",
                    fullname=session["fullname"],
                    now_date=now_date
                )

            # Check whether slot is already booked
            cursor.execute("""
                SELECT id
                FROM appointments
                WHERE doctor_id = ?
                AND appointment_date = ?
                AND appointment_time = ?
                AND status != 'Cancelled'
            """, (
                doctor_id,
                appointment_date,
                appointment_time
            ))

            existing_appointment = cursor.fetchone()

            if existing_appointment:
                return render_template(
                    "book_appointment.html",
                    doctor=doctor,
                    error="This appointment slot is already booked. Please select another time.",
                    fullname=session["fullname"],
                    now_date=now_date
                )

            # Save appointment
            cursor.execute("""
                INSERT INTO appointments
                (user_id, doctor_id, appointment_date, appointment_time)
                VALUES (?, ?, ?, ?)
            """, (
                session["user_id"],
                doctor_id,
                appointment_date,
                appointment_time
            ))

            conn.commit()

            return redirect(url_for("my_appointments"))

        # Display booking page
        return render_template(
            "book_appointment.html",
            doctor=doctor,
            error=None,
            fullname=session["fullname"],
            now_date=now_date
        )

    except Exception as e:
        conn.rollback()
        print("Appointment Booking Error:", str(e))
        return "Unable to book appointment. Please try again.", 500

    finally:
        conn.close()

# ==========================================
# MY APPOINTMENTS
# ==========================================

@app.route("/my_appointments")
def my_appointments():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                appointments.id,
                doctors.name AS doctor_name,
                doctors.specialty,
                appointments.appointment_date,
                appointments.appointment_time,
                appointments.status
            FROM appointments
            JOIN doctors
                ON appointments.doctor_id = doctors.id
            WHERE appointments.user_id = ?
            ORDER BY appointments.appointment_date DESC
        """, (session["user_id"],))

        appointment_list = cursor.fetchall()

        return render_template(
            "my_appointments.html",
            appointments=appointment_list,
            fullname=session["fullname"]
        )

    except Exception as e:
        print("My Appointments Error:", str(e))
        return "Unable to load appointments.", 500

    finally:
        conn.close()


# ==========================================
# CANCEL APPOINTMENT
# ==========================================

@app.route("/cancel_appointment/<int:appointment_id>", methods=["POST"])
def cancel_appointment(appointment_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE appointments
            SET status = 'Cancelled'
            WHERE id = ?
            AND user_id = ?
            AND status != 'Cancelled'
        """, (
            appointment_id,
            session["user_id"]
        ))

        conn.commit()

        if cursor.rowcount == 0:
            return "Appointment not found or already cancelled.", 404

        return redirect(url_for("my_appointments"))

    except Exception as e:
        conn.rollback()
        print("Cancel Appointment Error:", str(e))
        return "Unable to cancel appointment.", 500

    finally:
        conn.close()

# Initialize database when the application is loaded.
init_database()


# ==========================================
# RUN FLASK APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
