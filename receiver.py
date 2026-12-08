import meshtastic
from meshtastic.serial_interface import SerialInterface
from pubsub import pub
import time
import csv
from datetime import datetime
import os
from supabase import create_client, Client
import pandas as pd
import json
import ast


# Supabase credentials
SUPABASE_URL = "https://lcbdukvqbskzcmthjcfn.supabase.co"
SUPABASE_KEY = "sb_secret_hAo3OMZUUV-vBJ5hCz_c1g_MWvzgwet"
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY) 

# create csv file to save the messages
file_name = "mesh_messages.csv"
file_exists = os.path.isfile(file_name)

# Open CSV in append mode
csv_file = open(file_name, mode="a", newline="", encoding="utf-8")
csv_writer = csv.writer(csv_file)

# Write header only if file doesn't exist
if not file_exists:
    csv_writer.writerow([
        "tx_time",
        "rx_time",
        "sender",
        "green",
        "yellow",
        "brown",
        "unripe",
        "ripe",
        "overripe",
        "rotten"
    ])


print("🚀 Starting Meshtastic receiver...")

#interface = SerialInterface(devPath="/dev/ttyACM0")  # change if needed
interface = meshtastic.serial_interface.SerialInterface()

def on_receive(packet, interface):
    try:
        if "decoded" in packet: #Checks if packet has already been decoded by Meshtastic
            decoded = packet["decoded"]
            if decoded.get("portnum") == "TEXT_MESSAGE_APP":
                msg = decoded["payload"].decode("utf-8")

                #extract data from message
                sender_id = packet.get("fromId")
                rx_time = packet.get("rxTime")
                if rx_time:
                    rx_readable = datetime.fromtimestamp(rx_time)
                else:
                    rx_readable = datetime.now()   # fallback to sys time if rxTime is not available

                try:
                    msg_data = json.loads(msg)
                    tx_readable = msg_data.get("tx_time", "Not Available")
                except Exception:
                    tx_readable = "Not Available"               

                green = json.loads(msg).get("green", "Not Available")
                yellow = json.loads(msg).get("yellow", "Not Available")
                brown = json.loads(msg).get("brown", "Not Available")
                unripe = json.loads(msg).get("unripe", "Not Available")
                ripe = json.loads(msg).get("ripe", "Not Available")
                overripe = json.loads(msg).get("overripe", "Not Available")
                rotten = json.loads(msg).get("rotten", "Not Available")

                print("📡 Received:", msg)
                print("👤 Sender ID:", sender_id)
                print("⏰ Received Time:", rx_readable)
                print("⏳ Transmit Time:", tx_readable)
                print("green:",green)
                print("yellow:", yellow)
                print("brown:", brown)
                print("unripe:", unripe)
                print("ripe:", ripe)
                print("overripe:", overripe)
                print("rotten:", rotten)

                # Save to CSV
                csv_writer.writerow([tx_readable, rx_readable, sender_id, green, yellow, brown, unripe, ripe, overripe, rotten])
                csv_file.flush()

            
                # upload to server
                server_message = {
                    "sender_id": sender_id,
                    "transmit_time": tx_readable.isoformat() if isinstance(tx_readable, datetime) else tx_readable,
                    "receive_time": rx_readable.isoformat() if isinstance(rx_readable, datetime) else rx_readable,
                    "green" : green,
                    "yellow" : yellow,
                    "brown" : brown,
                    "unripe" : unripe,
                    "ripe" : ripe,
                    "overripe" : overripe,
                    "rotten" : rotten
                }

            
                try:
                    response = supabase.table("lora_data").insert(server_message).execute()
                    print("Inserted to cloud server:", response)
                    
                except Exception as e:
                    print("Upload failed:", e)

    except Exception as e:
            print("Error processing packet:", e)

pub.subscribe(on_receive, "meshtastic.receive")

print("✅ Listening for LoRa messages...")
while True:
    time.sleep(1)

