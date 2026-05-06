import cv2
import requests
import numpy as np
from ultralytics import YOLO
import threading
import time

class VideoSystem:
    def __init__(self, ip_cam_url, target_getter):
        self.url = ip_cam_url
        self.get_target = target_getter
        self.running = True

        print("\n--- A carregar YOLO 11n ---")
        self.model = YOLO("yolo11n.pt")

        try:
            self.model.model.fuse = lambda *args, **kwargs: self.model.model
        except:
            pass

        print("YOLO carregado!\n")

        self.current_frame = None
        self.detections = []
        self.lock = threading.Lock()

        self.colors_hsv = {
            "red":    [([0, 70, 50], [10, 255, 255]), ([170, 70, 50], [180, 255, 255])],
            "green":  [([36, 70, 50], [85, 255, 255])],
            "blue":   [([86, 70, 50], [130, 255, 255])],
            "black":  [([0, 0, 0], [180, 255, 50])],
            "yellow": [([20, 100, 100], [30, 255, 255])]
        }

        self.last_frame_time = 0
        self.fps_limit = 12

        threading.Thread(target=self.camera_loop, daemon=True).start()
        threading.Thread(target=self.detect_loop, daemon=True).start()

    def update_frame(self):
        now = time.time()

        if now - self.last_frame_time < 1.0 / self.fps_limit:
            return

        try:
            r = requests.get(self.url, timeout=0.4)
            if r.status_code == 200:
                img_arr = np.frombuffer(r.content, dtype=np.uint8)
                frame = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)

                if frame is not None:
                    with self.lock:
                        self.current_frame = frame
                    self.last_frame_time = now
        except:
            pass

    def camera_loop(self):
        while self.running:
            self.update_frame()
            time.sleep(0.01)

    def get_dominant_color(self, img_crop):
        if img_crop is None or img_crop.size == 0:
            return None
        hsv = cv2.cvtColor(img_crop, cv2.COLOR_BGR2HSV)

        max_pixels = 0
        best_color = None

        for name, ranges in self.colors_hsv.items():
            count = 0
            for r in ranges:
                mask = cv2.inRange(hsv, np.array(r[0]), np.array(r[1]))
                count += cv2.countNonZero(mask)
            if count > max_pixels:
                max_pixels = count
                best_color = name
        return best_color

    def detect_loop(self):
        while self.running:
            frame = None
            with self.lock:
                if self.current_frame is not None:
                    frame = self.current_frame.copy()

            if frame is None:
                time.sleep(0.05)
                continue

            results = self.model.predict(
                frame,
                imgsz=416,
                conf=0.45,
                iou=0.5,
                device="cpu",
                verbose=False
            )

            new_dets = []
            for res in results:
                for box in res.boxes:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    label = str(self.model.names[int(box.cls[0])]).lower()
                    conf = float(box.conf[0])

                    sub = frame[y1:y2, x1:x2]
                    color = self.get_dominant_color(sub)

                    new_dets.append({
                        "label": label,
                        "confidence": conf,
                        "color": color,
                        "box": [x1, y1, x2-x1, y2-y1]
                    })

            with self.lock:
                self.detections = new_dets

            time.sleep(0.02)

    def get_display_data(self):
        with self.lock:
            frame = self.current_frame
            dets = list(self.detections)

        if frame is None:
            return None, []

        disp = frame.copy()

        for d in dets:
            x, y, w, h = d["box"]
            txt = f"{d['label']} ({d['color']})"

            cv2.rectangle(disp, (x, y), (x+w, y+h), (0,255,0), 2)
            cv2.putText(disp, txt, (x, y-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

        return disp, dets
