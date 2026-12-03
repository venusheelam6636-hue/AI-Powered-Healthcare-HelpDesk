import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.ensemble import RandomForestClassifier
import joblib

print("Loading dataset...")

# Read dataset
df = pd.read_csv("dataset/Training.csv")

# Fill empty values
df.fillna("", inplace=True)

# Symptom columns
symptom_columns = [col for col in df.columns if col.startswith("Symptom")]

# Convert each row into a symptom list
symptoms = []

for _, row in df.iterrows():
    symptom_list = []

    for col in symptom_columns:
        symptom = str(row[col]).strip()

        if symptom != "":
            symptom_list.append(symptom)

    symptoms.append(symptom_list)

# Convert symptoms into binary features
mlb = MultiLabelBinarizer()

X = mlb.fit_transform(symptoms)

# Target column
y = df["Disease"]

print("Training Random Forest...")

model = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)

model.fit(X, y)

# Save model
joblib.dump(model, "model/disease_model.pkl")
joblib.dump(mlb, "model/mlb.pkl")

print("\n✅ Model Trained Successfully!")
print("Diseases :", len(model.classes_))
print("Symptoms :", len(mlb.classes_))