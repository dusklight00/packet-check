import csv
import os
from ml.feature_extractor import extract_features

DATASET_FILE = "ml/dataset.csv"

def save_packet(packet_dict, label):
    features = extract_features(packet_dict)

    # Add label
    features["label"] = label

    file_exists = os.path.isfile(DATASET_FILE)

    with open(DATASET_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=features.keys())

        # write header once
        if not file_exists:
            writer.writeheader()

        writer.writerow(features)
