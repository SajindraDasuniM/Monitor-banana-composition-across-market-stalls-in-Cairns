from ultralytics import YOLO
import cv2

model = YOLO("yolov8n.pt")  # pretrained

img = cv2.imread("banana.jpg")
results = model(img)

boxes = results[0].boxes.xyxy  # bounding boxes