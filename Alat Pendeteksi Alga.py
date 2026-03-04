import torch 
import torch.nn as nn 
import torchvision.transforms as transforms 
import torchvision.models as models 
import time 
from datetime import datetime 
import pytz  
from picamera2 import Picamera2 
from PIL import Image 
import numpy as np 
import cv2 
import pyrebase 
import BlynkLib  

# ========== BLYNK CONFIG ========== 
BLYNK_AUTH = 'XeyGA6FIWlIhNsuIvIblUUUqJX4LQ9Db'  
blynk = BlynkLib.Blynk(BLYNK_AUTH, server='blynk.cloud', port=80) 

# ========== Firebase Config ========== 
firebase_config = { 
"apiKey": "AIzaSyC62Uze7MHqcRFAuQiiO0aueIsS5IOegXY", 
"authDomain": "algae-detector.firebaseapp.com", 
    "databaseURL": "https://algae-detector-default-rtdb.firebaseio.com", 
    "storageBucket": "algae-detector.appspot.com" 
} 
firebase = pyrebase.initialize_app(firebase_config) 
db = firebase.database() 
 
# ========== Load Model ========== 
device = torch.device("cpu") 
model = models.mobilenet_v2(pretrained=False) 
model.classifier[1] = nn.Linear(model.classifier[1].in_features, 2) 
model.load_state_dict(torch.load("mobilenetv2_algae_rpi.pth", map_location=device)) 
model.eval() 
 
# ========== Transform ========== 
transform = transforms.Compose([ 
    transforms.Resize((128, 128)), 
    transforms.ToTensor(), 
    transforms.Normalize(mean=[0.5]*3, std=[0.5]*3) 
]) 
 
# ========== Inisialisasi Kamera ========== 
picam2 = Picamera2() 
picam2.configure(picam2.create_still_configuration()) 
picam2.start() 
 
# ========== Firebase Logging ========== 
def log_to_firebase(status): 
    wib = pytz.timezone("Asia/Jakarta") 
    timestamp = datetime.now(wib).strftime("%Y-%m-%d %H:%M:%S") 
    db.child("alga").child("statusAlga").set({"status": status, "timestamp": timestamp}) 
    db.child("alga").child("history").push({"status": status, "timestamp": timestamp}) 
 
# ========== Kirim ke Blynk ========== 
def send_to_blynk(status): 
    blynk.virtual_write(2, status) 
 
# ========== Crop dan Transformasi ========== 
crop_points = [] 
 
def mouse_callback(event, x, y, flags, param): 
    global crop_points 
    if event == cv2.EVENT_LBUTTONDOWN and len(crop_points) < 4: 
        crop_points.append((x, y)) 
        print(f"Titik {len(crop_points)}: ({x}, {y})") 
 
def crop_image(image, points): 
    width, height = 250, 100  # rasio 1:2.5 
    dst_pts = np.float32([ 
        [0, 0], 
        [width - 1, 0], 
        [width - 1, height - 1], 
        [0, height - 1] 
    ]) 
    src_pts = np.float32(points) 
    M = cv2.getPerspectiveTransform(src_pts, dst_pts) 
    return cv2.warpPerspective(image, M, (width, height)) 
 
def detect_algae(image): 
    image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB) 
    image_pil = Image.fromarray(image_rgb) 
    image_tensor = transform(image_pil).unsqueeze(0).to(device) 
    with torch.no_grad(): 
        output = model(image_tensor) 
        _, pred = torch.max(output, 1) 
    return pred.item() == 1  # 1 = kotor 
 
# ========== Ambil Gambar dan Resize ========== 
print("Mengambil gambar awal...") 
time.sleep(2) 
original_image = picam2.capture_array() 
 
display_width = 1000 
scale_ratio = display_width / original_image.shape[1] 
resized_image = cv2.resize(original_image, (display_width, int(original_image.shape[0] * scale_ratio))) 
 
cv2.namedWindow("Tentukan Area Kolam", cv2.WINDOW_NORMAL) 
cv2.imshow("Tentukan Area Kolam", resized_image) 
cv2.setMouseCallback("Tentukan Area Kolam", mouse_callback) 
 
print("Silakan klik 4 titik sudut kolam (searah jarum jam)...") 
 
while True: 
    temp = resized_image.copy() 
    for pt in crop_points: 
        cv2.circle(temp, pt, 5, (0, 255, 0), -1) 
    cv2.imshow("Tentukan Area Kolam", temp) 
    if len(crop_points) == 4: 
        break 
 
    if cv2.waitKey(1) & 0xFF == 27: 
        print("Dibatalkan.") 
        exit() 
 
cv2.destroyAllWindows() 
 
real_points = [(int(x / scale_ratio), int(y / scale_ratio)) for x, y in crop_points] 
print("Titik crop area (asli):", real_points) 
 
# ========== Looping Utama ========== 
try: 
    while True: 
        blynk.run()   
        image = picam2.capture_array() 
        cropped = crop_image(image, real_points) 
        algae_detected = detect_algae(cropped) 
        status = "Alga Terdeteksi" if algae_detected else "Alga Tidak Terdeteksi" 
         
        wib = pytz.timezone("Asia/Jakarta") 
        current_time = datetime.now(wib).strftime('%H:%M:%S') 
        print(f"[{current_time}] Prediksi: {status}") 
         
        log_to_firebase(status) 
        send_to_blynk(status)   
        time.sleep(10 if algae_detected else 5) 
 
except KeyboardInterrupt: 
    print("\nDihentikan oleh user.") 