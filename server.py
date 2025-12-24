from flask import Flask, request, jsonify
import joblib
import pandas as pd
from feature_extractor import extract_features
import os
from dotenv import load_dotenv
import requests

load_dotenv("bitly.env")
load_dotenv("safebrowsing.env")
BITLY_TOKEN = os.getenv("BITLY_TOKEN")
GOOGLE_API_KEY = os.getenv("GOOGLE_SAFE_BROWSING_KEY")

# Warn if API key is missing
if not GOOGLE_API_KEY:
    print("Google Safe Browsing API key not set")

app = Flask(__name__)

# Load model and scaler
print("Loading model and scaler...")
model = joblib.load("new_model.pkl")
scaler = joblib.load("new_scaler.pkl")
FEATURE_NAMES = scaler.feature_names_in_
print("Model and scaler loaded successfully!")

# ----------------------------
# Bitly expansion function
# ----------------------------
def expand_bitly_url(url):
    import re
    # Only expand bit.ly / bitly.com URLs
    if not any(domain in url for domain in ["bit.ly", "bitly.com"]):
        return url
    try:
        # Remove https:// or http://
        bitlink_id = re.sub(r"^https?://", "", url)
        headers = {
            "Authorization": f"Bearer {BITLY_TOKEN}",
            "Content-Type": "application/json"
        }
        response = requests.post(
            "https://api-ssl.bitly.com/v4/expand",
            headers=headers,
            json={"bitlink_id": bitlink_id},
            timeout=5
        )
        if response.status_code == 200:
            return response.json().get("long_url", url)
        else:
            print("Bitly expand failed:", response.text)
    except Exception as e:
        print("Bitly expand exception:", e)
    return url

# ----------------------------
# Google blacklist function
# ----------------------------

def check_google_safe_browsing(url):
    endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={GOOGLE_API_KEY}"

    payload = {
        "client": {
            "clientId": "phishhooks",
            "clientVersion": "1.0"
        },
        "threatInfo": {
            "threatTypes": [
                "MALWARE",
                "SOCIAL_ENGINEERING",
                "UNWANTED_SOFTWARE",
                "POTENTIALLY_HARMFUL_APPLICATION"
            ],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}]
        }
    }

    response = requests.post(endpoint, json=payload, timeout=5)
    data = response.json()

    return "matches" in data


@app.route("/")
def home():
    print("Home route accessed")
    return "Phishing Detection API is running!"

@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json(force=True)
        if "url" not in data or not data["url"]:
            return jsonify({"error": "Missing 'url' in request"}), 400

        original_url = url = data["url"]

        # 🔍 Check original URL with Google Safe Browsing
        if check_google_safe_browsing(original_url):
            return jsonify({
                "prediction": "Phishing",
                "stage": "pre-expansion",
                "source": "Google Safe Browsing",
                "expanded_url": original_url,
                "confidence": 100.0
            })

        # Expand short URLs (Bitly, etc.)
        expanded_url = expand_bitly_url(original_url)

        # 🔍 Check expanded URL
        if expanded_url != original_url and check_google_safe_browsing(expanded_url):
            return jsonify({
                "prediction": "Phishing",
                "stage": "post-expansion",
                "source": "Google Safe Browsing",
                "expanded_url": expanded_url,
                "confidence": 100.0
            })

        features_dict = extract_features(expanded_url)
        ordered_features = [features_dict[f] for f in FEATURE_NAMES]
        df_features = pd.DataFrame([ordered_features], columns=FEATURE_NAMES)
        features_scaled = scaler.transform(df_features)

        prediction = model.predict(features_scaled)[0]
        probabilities = model.predict_proba(features_scaled)[0]
        class_labels = model.classes_

        benign_index = list(class_labels).index("benign")
        phishing_index = list(class_labels).index("phishing")
        prob_benign = probabilities[benign_index]
        prob_phishing = probabilities[phishing_index]

        return jsonify({
            "prediction": prediction.capitalize(),
            "stage": "none",
            "source": "ML Model",
            "expanded_url": expanded_url if expanded_url != original_url else None,
            "prob_benign": round(prob_benign * 100, 2),
            "prob_phishing": round(prob_phishing * 100, 2)
        })


    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("Starting Flask server...")
    app.run(host="0.0.0.0", port=5000, debug=True)
