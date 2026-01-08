from scapy.all import sniff

def packet_callback(packet):
    """Callback function to process each sniffed packet."""
    print(packet.summary())

# Sniff packets; 'prn' specifies the callback, 'count' limits the number of packets
sniff(prn=packet_callback, count=10)
