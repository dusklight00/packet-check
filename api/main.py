from flask import Flask, request
from flask_cors import CORS, cross_origin
from functions.packets import (
    get_layers_list,
    get_layer_options,
    create_instance_with_option,
    packet_to_dict,
    check_packet_code,
)
from functions.utils import generate_uuid, auto_convert
from multiprocessing import Process, Queue
from scapy.all import send, sniff
import json

# 🔥 ML imports
from ml.data_collector import save_packet

app = Flask(__name__)
CORS(app)

queue = Queue()

PACKETS = dict()
CHECKS = dict()
CHECKS["port_4444_attack"] = """
def check(packet):
    for layer in packet['packet_layers']:
        if layer['layer_name'] == 'TCP':
            if int(layer['options'].get('dport', 0)) == 4444:
                return True
    return False
"""
SNIFF_PROCESS = None


# =========================
# Packet Sniffing
# =========================

def packet_callback(packet, queue):
    queue.put(packet)


def start_sniffing(queue, filter=""):
    sniff(prn=lambda packet: packet_callback(packet, queue), filter=filter)


def get_sniffed_packets(queue):
    sniffed_packets = []

    while not queue.empty():
        packet = queue.get()
        packet_dict = packet_to_dict(packet)
        packet_dict["packet_object"] = packet
        sniffed_packets.append(packet_dict)

    return sniffed_packets


# =========================
# API ENDPOINTS
# =========================

@app.route("/get_layers_list")
@cross_origin()
def get_layers_list_endpoint():
    return {"layers": get_layers_list()}


@app.route("/get_layer_fields")
@cross_origin()
def get_layer_fields_endpoint():
    layer_name = request.args.get("layer_name")
    return {"fields": get_layer_options(layer_name)}


@app.route("/create_packet")
@cross_origin()
def create_packet_endpoint():
    packet_name = request.args.get("packet_name")
    layers = json.loads(request.args.get("layers"))

    if not layers:
        return {"error": "No layers provided"}

    layer_instances = []

    for layer in layers:
        layer_name = layer["layer_name"]
        options = layer["options"]

        for key, value in options.items():
            options[key] = auto_convert(value)

        instance = create_instance_with_option(layer_name, options)
        layer_instances.append(instance)

    packet = layer_instances[0]
    for layer in layer_instances[1:]:
        packet = packet / layer

    packet_id = generate_uuid()
    PACKETS[packet_id] = {
        "packet_name": packet_name,
        "packet": packet,
    }

    return {"packet_id": packet_id}


@app.route("/get_all_packet_ids")
@cross_origin()
def get_all_packet_ids_endpoint():
    return {
        packet_id: pkt["packet_name"]
        for packet_id, pkt in PACKETS.items()
    }


@app.route("/get_packet")
@cross_origin()
def get_packet_endpoint():
    packet_id = request.args.get("packet_id")
    pkt = PACKETS.get(packet_id)

    packet_dict = packet_to_dict(pkt["packet"])

    return {
        "packet_name": pkt["packet_name"],
        "packet": packet_dict,
    }


@app.route("/remove_packet")
@cross_origin()
def remove_packet_endpoint():
    packet_id = request.args.get("packet_id")
    PACKETS.pop(packet_id, None)
    return {"success": True}


@app.route("/send_packet")
@cross_origin()
def send_packet_endpoint():
    packet_id = request.args.get("packet_id")
    send(PACKETS[packet_id]["packet"])
    return {"success": True}


# =========================
# 🔥 SNIFF + ML DATASET COLLECTION
# =========================

@app.route("/sniff")
@cross_origin()
def sniff_endpoint():
    sniffed_packets = get_sniffed_packets(queue)

    for packet in sniffed_packets:
        is_malicious = 0

        # 🧠 Rule-based labeling
        for name, code in CHECKS.items():
            result = check_packet_code(packet, code)
            if str(result).strip() == "True":
                is_malicious = 1
                break

        packet["is_malicious"] = bool(is_malicious)

        # 🔥 SAVE FOR ML TRAINING
        save_packet(packet, is_malicious)

        # remove raw scapy object before response
        packet.pop("packet_object", None)

    return {"sniffed_packets": sniffed_packets}


@app.route("/start_sniff")
@cross_origin()
def start_sniff_endpoint():
    global SNIFF_PROCESS

    if SNIFF_PROCESS is not None:
        return {"success": False}

    filter_value = request.args.get("filter", "")
    SNIFF_PROCESS = Process(
        target=start_sniffing,
        args=(queue, filter_value),
    )
    SNIFF_PROCESS.start()

    return {"success": True}


@app.route("/stop_sniff")
@cross_origin()
def stop_sniff_endpoint():
    global SNIFF_PROCESS

    if SNIFF_PROCESS is None:
        return {"success": False}

    SNIFF_PROCESS.terminate()
    SNIFF_PROCESS = None
    return {"success": True}


# =========================
# Rule-based checks
# =========================

@app.route("/get_checks")
@cross_origin()
def get_checks_endpoint():
    return {"checks": CHECKS}


@app.route("/add_check", methods=["POST"])
@cross_origin()
def add_check_endpoint():
    data = request.get_json()
    CHECKS[data["name"]] = data["code"]
    return {"success": True}


@app.route("/remove_check", methods=["POST"])
@cross_origin()
def remove_check_endpoint():
    data = request.get_json()
    CHECKS.pop(data["name"], None)
    return {"success": True}


# =========================
# RUN
# =========================

if __name__ == "__main__":
    app.run(debug=True)
