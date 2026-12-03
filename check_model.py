import joblib

model = joblib.load("model/disease_model.pkl")

print(type(model))
print(model)