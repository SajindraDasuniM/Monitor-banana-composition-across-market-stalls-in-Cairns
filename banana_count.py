import cv2
from matplotlib import image
import numpy as np
import matplotlib.pyplot as plt
import time
import os
from datetime import datetime
import meshtastic
import meshtastic.serial_interface
import json

from ultralytics import YOLO


# yolo model
model = YOLO('/home/cave/Banana_project/Banana_project/trained_models/best.pt')  # Load a custom model
img_size = 416

# Connect to your LoRa node via USB
iface = meshtastic.serial_interface.SerialInterface()

# USB mount path
#usb_path = "/media/cave/D0B0-8015/images"
usb_path = "/media/cave/74c982c7-a29e-4b6a-8195-233d744ff762/images"
os.makedirs(usb_path, exist_ok=True)  # make folder if not exists

# Open pc camera (/dev/video1)
#cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
cap = cv2.VideoCapture("/dev/video0", cv2.CAP_V4L2)
time.sleep(2)  # wait 2 seconds to warn up camera

if not cap.isOpened():
    raise RuntimeError("Camera could not be opened")

# Warm up camera
for _ in range(5):
    cap.read()
try:
    while True:
        ret, frame = cap.read()
        if not ret or frame is None or frame.size == 0:
            raise RuntimeError("Failed to capture frame")
            continue
        if ret:
            # filename with timestamp
            filename = datetime.now().strftime("image_%Y%m%d_%H%M%S.jpg") # create unique filename based on timestamp
            full_path = os.path.join(usb_path, filename)

            # save image to USB
            cv2.imwrite(full_path, frame)
            print("Saved to USB:", full_path)

            #img = cv2.imread(full_path)  # Load the saved image for analysis
            img =frame.copy() # Use the captured frame directly for analysis instead of reloading from disk 

            #Predict with yolo
            results = model.predict(source= img, show=False, show_labels=True, show_boxes=True, conf=0.4,iou=0.7)
            result = results[0]
            class_ids = result.boxes.cls.cpu().numpy()
            class_names = [result.names[int(i)] for i in class_ids]

            counts = meshtastic.Counter(class_names)
            overripe = counts.get('overripe', 0)
            ripe = counts.get('ripe', 0)
            rotten = counts.get('rotten', 0)
            unripe = counts.get('unripe', 0)


            # Analyze the picture
            if img is None:
                raise FileNotFoundError("Could not load image 'banana.jpg'.") 
            
            img = cv2.resize(img, (img_size, img_size))
            # convert to HSV color space
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

            #HSV ranges
            GREEN_LOWER  = np.array([35, 50, 50])
            GREEN_UPPER  = np.array([85, 255, 255])

            YELLOW_LOWER = np.array([20, 100, 100])
            YELLOW_UPPER = np.array([35, 255, 255])

            BROWN_LOWER  = np.array([5,  50,  20])
            BROWN_UPPER  = np.array([20, 255, 200])

            # Create masks
            mask_green  = cv2.inRange(hsv, GREEN_LOWER, GREEN_UPPER)
            mask_yellow = cv2.inRange(hsv, YELLOW_LOWER, YELLOW_UPPER)
            mask_brown  = cv2.inRange(hsv, BROWN_LOWER, BROWN_UPPER)

            # Count pixels
            green_pixels  = cv2.countNonZero(mask_green)
            yellow_pixels = cv2.countNonZero(mask_yellow)
            brown_pixels  = cv2.countNonZero(mask_brown)
            total_pixels = green_pixels + yellow_pixels + brown_pixels
            
            # Avoid division by zero
            if total_pixels == 0:
                raise ValueError("No banana pixels detected")

            # Calculate percentages
            green_pct  = (green_pixels  / total_pixels) * 100
            yellow_pct = (yellow_pixels / total_pixels) * 100
            brown_pct  = (brown_pixels  / total_pixels) * 100

            # Prepare data to be sent
            banana_data = {
                "tx_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"), # Embed transmit timestamp for end-to-end latency tracking
                "green": f"{green_pct:.2f}",
                "yellow": f"{yellow_pct:.2f}",
                "brown": f"{brown_pct:.2f}",
                "unripe" : f"{unripe}",
                "ripe": f"{ripe}",
                "overripe": f"{overripe}",
                "rotten": f"{rotten}"
            }
            iface.sendText(json.dumps(banana_data))
            print("Data sent:", banana_data)
        
        time.sleep(30)  # wait 5 minutes

except KeyboardInterrupt:
    print("Stopped by user")

cap.release()
cv2.destroyAllWindows()
