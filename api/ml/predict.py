import joblib
from .feature_extractor import extract_features
import pandas as pd

model = joblib.load("ml/model.pkl")

def predict_packet(packet_dict):
    features = extract_features(packet_dict)
    df = pd.DataFrame([features])
    prediction = model.predict(df)[0]
    return bool(prediction)
