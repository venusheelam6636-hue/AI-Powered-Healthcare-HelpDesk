import sqlite3

# Connect to the database
conn = sqlite3.connect("healthcare.db")

# Create cursor
cursor = conn.cursor()


# ==========================================
# USERS TABLE
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fullname TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL
)
""")


# ==========================================
# DISEASE PREDICTION HISTORY TABLE
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    disease TEXT NOT NULL,
    symptoms TEXT NOT NULL,
    confidence REAL NOT NULL,
    prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# OLD CHAT HISTORY TABLE
# Keep this so existing data is not affected
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    chat_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# NEW CONVERSATIONS TABLE
# One row = One complete chat conversation
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT 'New Chat',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (user_id) REFERENCES users(id)
)
""")


# ==========================================
# NEW MESSAGES TABLE
# Stores every message inside a conversation
# ==========================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (conversation_id)
    REFERENCES conversations(id)
)
""")


# Save changes
conn.commit()

# Close database
conn.close()


print("Database tables created successfully!")
print("Users table ready")
print("Prediction history ready")
print("Chat conversations ready")
print("Chat messages ready")