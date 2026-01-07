# ml/feature_extractor.py
def extract_features(packet_dict):
    # 🔒 FIXED feature schema
    features = {
        "num_layers": 0,
        "packet_length": 0,
        "ip_ttl": 0,
        "ip_len": 0,
        "tcp_sport": 0,
        "tcp_dport": 0,
        "udp_sport": 0,
        "udp_dport": 0,
    }

    features["num_layers"] = len(packet_dict["packet_layers"])
    features["packet_length"] = len(packet_dict["packet_summary"])

    for layer in packet_dict["packet_layers"]:
        lname = layer["layer_name"]
        opts = layer["options"]

        if lname == "IP":
            features["ip_ttl"] = int(opts.get("ttl", 0))
            features["ip_len"] = int(opts.get("len", 0))

        elif lname == "TCP":
            features["tcp_sport"] = int(opts.get("sport", 0))
            features["tcp_dport"] = int(opts.get("dport", 0))

        elif lname == "UDP":
            features["udp_sport"] = int(opts.get("sport", 0))
            features["udp_dport"] = int(opts.get("dport", 0))

    return features

