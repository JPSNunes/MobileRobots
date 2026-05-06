from flask import Flask, render_template, Response, jsonify, request
import cv2, threading, time
import speech_recognition as sr
from camera_vision import VideoSystem
from robot_control import RobotController
import keyboard

IPCAM_URL = "http://192.168.1.186:8080/shot.jpg"
app = Flask(__name__)

last_voice_text = "À espera de comandos..."
video_sys = None
robot_ctrl = None
follow_target = {"label": None, "color": None}

def on_voice_heard(text):
    global last_voice_text
    last_voice_text = text

def voice_loop():
    r = sr.Recognizer()
    try:
        mic = sr.Microphone()
    except:
        print("ERRO: Microfone não encontrado!")
        return

    print("Sistema de voz iniciado...")
    while True:
        with mic as source:
            r.adjust_for_ambient_noise(source)
            print("🎤 A ouvir...")
            audio = r.listen(source)
        try:
            text = r.recognize_google(audio, language="pt-PT")
            print("🎤 Ouvi:", text)
            on_voice_heard(text)
            if robot_ctrl:
                robot_ctrl.process_command(text)
        except Exception as e:
            print("Erro na voz:", e)

def set_follow_target(obj_label, obj_color):
    global follow_target
    follow_target["label"] = obj_label
    follow_target["color"] = obj_color

def keyboard_loop(robot):
    last_cmd = None
    while True:
        cmd = None
        if keyboard.is_pressed("w"): cmd = "forward"
        elif keyboard.is_pressed("s"): cmd = "back"
        elif keyboard.is_pressed("a"): cmd = "left"
        elif keyboard.is_pressed("d"): cmd = "right"
        else: cmd = "stop"

        if cmd != last_cmd:
            robot.process_command(cmd)
            last_cmd = cmd
        time.sleep(0.05)

def start_systems():
    global video_sys, robot_ctrl, follow_target
    follow_target = {"label": None, "color": None}
    print("A iniciar sistemas...")
    video_sys = VideoSystem(
        ip_cam_url=IPCAM_URL,
        target_getter=lambda: follow_target
    )
    robot_ctrl = RobotController(
        status_callback=on_voice_heard,
        follow_setter=set_follow_target,
        video_system=video_sys
    )
    threading.Thread(target=keyboard_loop, args=(robot_ctrl,), daemon=True).start()
    threading.Thread(target=video_sys.detect_loop, daemon=True).start()
    threading.Thread(target=video_sys.camera_loop, daemon=True).start()
    threading.Thread(target=voice_loop, daemon=True).start()
    print("Sistemas prontos!")

@app.route('/video_feed')
def video_feed():
    def gen():
        while True:
            time.sleep(0.08)
            video_sys.update_frame()
            frame, _ = video_sys.get_display_data()
            if frame is not None:
                _, buffer = cv2.imencode('.jpg', frame)
                yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            else:
                time.sleep(0.1)
    return Response(gen(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/data')
def data():
    _, detections = video_sys.get_display_data()
    return jsonify({
        "objects": detections,
        "voice_text": last_voice_text,
        "follow_target": follow_target
    })

@app.route('/set_target', methods=['POST'])
def set_target():
    data = request.json
    label = data.get("label")
    color = data.get("color")
    if not label:
        return jsonify({"status": "error", "msg": "Missing label"})
    if robot_ctrl:
        robot_ctrl.process_command(f"follow {color or ''} {label or ''}".strip())
    else:
        return jsonify({"status": "error", "msg": "Robot controller not ready"})
    return jsonify({"status": "ok"})

@app.route('/')
def index():
    return render_template('index.html')

if __name__ == '__main__':
    start_systems()
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    finally:
        if video_sys: video_sys.running = False
        if robot_ctrl: robot_ctrl.running = False
