import cv2 
import os 
import numpy as np 
import re 

def sort_numerical(filenames): 
    def extract_number(f): 
        match = re.search(r'\d+', f) 
        return int(match.group()) if match else -1 
    return sorted(filenames, key=extract_number) 

def ambil_titik_manual(img, scale=0.6): 
    points = [] 
    display_img = cv2.resize(img.copy(), None, fx=scale, fy=scale) 

    def mouse_click(event, x, y, flags, param): 
        if event == cv2.EVENT_LBUTTONDOWN and len(points) < 6: 
            real_x = int(x / scale) 
            real_y = int(y / scale) 
            points.append((real_x, real_y)) 
            print(f'Titik {len(points)}: ({real_x}, {real_y})') 
            cv2.circle(display_img, (x, y), 4, (0, 0, 255), -1) 
            cv2.imshow("Gambar", display_img) 

    cv2.imshow("Gambar", display_img) 
    cv2.setMouseCallback("Gambar", mouse_click) 
    cv2.waitKey(0) 
    cv2.destroyAllWindows() 
    return points if len(points) >= 4 else None 

def transform_trapesium(img, points, output_height=750): 
    output_width = int(output_height / 2) 

    if len(points) > 4: 
        points = cv2.convexHull(np.array(points)).reshape(-1, 2) 

    rect = cv2.boundingRect(np.array(points)) 
    (x, y, w, h) = rect 
    box = np.array([ 
        [x, y], 
        [x + w, y], 
        [x + w, y + h], 
        [x, y + h] 
    ], dtype=np.float32) 

    src_pts = np.float32(cv2.approxPolyDP(points.astype(np.float32), epsilon=10, closed=True)[:4]) 
    dst_pts = np.float32([ 
        [0, 0], 
        [output_width - 1, 0], 
        [output_width - 1, output_height - 1], 
        [0, output_height - 1] 
    ]) 

    matrix = cv2.getPerspectiveTransform(src_pts, dst_pts) 
    result = cv2.warpPerspective(img, matrix, (output_width, output_height)) 
    return result 

input_folder = "kotor/" 
output_folder = "hasil_crop/kotor" 
os.makedirs(output_folder, exist_ok=True) 

all_files = [f for f in os.listdir(input_folder) if f.lower().endswith(('.jpg', '.png'))] 
sorted_files = sort_numerical(all_files) 

for filename in sorted_files: 
    path_gambar = os.path.join(input_folder, filename) 
    print(f'\nMemproses: {path_gambar}') 

    img = cv2.imread(path_gambar) 
    if img is None: 
        print(f"❌ Gagal membuka: {filename}") 
        continue 

    points = ambil_titik_manual(img) 
    if points: 
        hasil_crop = transform_trapesium(img, np.array(points), output_height=750) 
        output_path = os.path.join(output_folder, filename) 
        cv2.imwrite(output_path, hasil_crop) 
        print(f'✅ Disimpan: {output_path}') 
    else: 
        print("⚠️ Gagal: Titik kurang dari 4") 