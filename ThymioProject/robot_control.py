import speech_recognition as sr
from thymiodirect import Connection, Thymio
import time, random, threading

try:
    import pyttsx3
    _tts_engine = pyttsx3.init()

    def _speak_async(text):
        def _run():
            try:
                _tts_engine.say(text)
                _tts_engine.runAndWait()
            except:
                pass
        threading.Thread(target=_run, daemon=True).start()

except Exception:
    _tts_engine = None

    def _speak_async(text):
        return

MIC_INDEX = 1

class RobotController:
    def __init__(self, status_callback, follow_setter=None, video_system=None):
        self.status_callback = status_callback
        self.follow_setter = follow_setter
        self.video_system = video_system
        self.th = None
        self.node_id = None
        self.connected = False
        self.running = True
        self.current_mode = None
        self.follow_label = None
        self.follow_color = None
        self.pid_kp = 0.8
        self.pid_ki = 0.002
        self.pid_kd = 0.15
        self.pid_integral = 0.0
        self.pid_last_error = 0.0
        self.robot_lock = threading.Lock()

        try:
            port = Connection.serial_default_port()
            self.th = Thymio(serial_port=port, on_connect=lambda nid: print(f"Thymio {nid} conectado"))
            self.th.connect()
            self.node_id = self.th.first_node()
            self.connected = True
            print("Robô pronto")
        except Exception as e:
            print(f"Thymio não detetado: {e}")
            self.connected = False

    def stop_motors(self):
        if not self.connected:
            return
        try:
            with self.robot_lock:
                self.th[self.node_id]["motor.left.target"] = 0
                self.th[self.node_id]["motor.right.target"] = 0
                self.th[self.node_id]["leds.top"] = [0, 0, 0]
                self.th[self.node_id]["leds.bottom.left"] = [0, 0, 0]
                self.th[self.node_id]["leds.bottom.right"] = [0, 0, 0]
        except:
            pass

    def process_command(self, cmd):
        cmd = cmd.lower()
        self.current_mode = None
        self.stop_motors()
        time.sleep(0.1)
        if self.follow_setter and "follow" not in cmd:
            try:
                self.follow_setter(None, None)
            except:
                pass

        if "stop" in cmd:
            self.status_callback("Stopped")
            _speak_async("Stopped")
            self.stop_motors()

        elif "forward" in cmd:
            if self.connected:
                with self.robot_lock:
                    self.th[self.node_id]["motor.left.target"] = 150
                    self.th[self.node_id]["motor.right.target"] = 150
            self.status_callback("Moving forward")
            _speak_async("Moving forward")

        elif "back" in cmd:
            if self.connected:
                with self.robot_lock:
                    self.th[self.node_id]["motor.left.target"] = -150
                    self.th[self.node_id]["motor.right.target"] = -150
            self.status_callback("Moving back")
            _speak_async("Moving back")

        elif "left" in cmd and "follow" not in cmd:
            if self.connected:
                with self.robot_lock:
                    self.th[self.node_id]["motor.left.target"] = -100
                    self.th[self.node_id]["motor.right.target"] = 100
            self.status_callback("Turning left")
            _speak_async("Turning left")

        elif "right" in cmd and "follow" not in cmd:
            if self.connected:
                with self.robot_lock:
                    self.th[self.node_id]["motor.left.target"] = 100
                    self.th[self.node_id]["motor.right.target"] = -100
            self.status_callback("Turning right")
            _speak_async("Turning right")

        elif "follow" in cmd:
            tokens = cmd.replace(",", " ").split()
            color = None
            label = None
            colors = ["red", "green", "blue", "yellow", "black"]
            objects = ["person", "bottle", "cup", "phone", "book", "chair", "dog", "cat"]

            for c in colors:
                if c in tokens:
                    color = c
                    break
            for o in objects:
                if o in tokens:
                    label = o
                    break

            self.follow_label = label
            self.follow_color = color

            if self.follow_setter:
                try:
                    self.follow_setter(label, color)
                except:
                    pass

            self.current_mode = 'smart_follow'
            threading.Thread(target=self._smart_follow_loop, daemon=True).start()
            self.status_callback(f"Smart Following {color or ''} {label or ''}".strip())
            _speak_async(f"Following {color or ''} {label or ''}".strip())

        elif "red" in cmd:
            self.current_mode = 'red'
            threading.Thread(target=self._red_loop, daemon=True).start()
            self.status_callback("Red mode")
            _speak_async("Red alert")

        elif "patrol" in cmd:
            self.current_mode = 'patrol'
            threading.Thread(target=self._patrol_loop, daemon=True).start()
            self.status_callback("Patrolling")
            _speak_async("Patrolling")

    def audio_listener_loop(self):
        r = sr.Recognizer()
        r.energy_threshold = 300
        r.dynamic_energy_threshold = True
        r.pause_threshold = 0.8
        r.phrase_threshold = 0.3
        r.non_speaking_duration = 0.5

        try:
            mic = sr.Microphone(device_index=MIC_INDEX)
            with mic as source:
                r.adjust_for_ambient_noise(source, duration=2)
        except Exception as e:
            self.status_callback(f"Erro Mic: {e}")
            return

        while self.running:
            try:
                with mic as source:
                    audio = r.listen(source)
                    try:
                        command = r.recognize_google(audio, language="en-US").strip()
                        self.status_callback(command)
                        self.process_command(command)
                    except sr.UnknownValueError:
                        pass
                    except sr.RequestError:
                        self.status_callback("Speech service unavailable")
            except Exception as e:
                print("Audio error:", e)

    def _smart_follow_loop(self):
        if self.video_system is None:
            self.status_callback("Smart follow requires video system")
            return

        while self.current_mode == 'smart_follow' and self.running:
            _, dets = self.video_system.get_display_data()
            frame = self.video_system.current_frame
            if frame is None or not dets:
                time.sleep(0.05)
                continue

            fw = frame.shape[1]
            zone_left = fw // 3
            zone_right = 2 * fw // 3

            candidates = []
            for d in dets:
                if self.follow_label and d["label"] == self.follow_label:
                    candidates.append(d)
            if not candidates:
                candidates = dets

            target = max(candidates, key=lambda x: x["box"][2]*x["box"][3])
            x, y, w, h = target["box"]
            center_x = x + w // 2

            if center_x < zone_left:
                left_motor, right_motor = 100, 180
            elif center_x > zone_right:
                left_motor, right_motor = 180, 100
            else:
                left_motor = right_motor = 180

            if self.connected:
                with self.robot_lock:
                    self.th[self.node_id]["motor.left.target"] = left_motor
                    self.th[self.node_id]["motor.right.target"] = right_motor
                    self.th[self.node_id]["leds.top"] = [0, 32, 0]

            time.sleep(0.08)

        self.stop_motors()

    def _red_loop(self):
        while self.current_mode == 'red' and self.running:
            if self.connected:
                try:
                    with self.robot_lock:
                        self.th[self.node_id]["leds.top"] = [32, 0, 0]
                        self.th[self.node_id]["motor.left.target"] = random.randint(-300, 300)
                        self.th[self.node_id]["motor.right.target"] = random.randint(-300, 300)
                except:
                    pass

            time.sleep(0.4)

            if self.connected:
                try:
                    with self.robot_lock:
                        self.th[self.node_id]["leds.top"] = [0, 0, 0]
                except:
                    pass

            time.sleep(0.2)

        self.stop_motors()

    def _patrol_loop(self):
        while self.current_mode == 'patrol' and self.running:
            if self.connected:
                try:
                    prox = self.th[self.node_id]["prox.horizontal"]
                    left_sum = prox[0] + prox[1]
                    front = prox[2]
                    right_sum = prox[3] + prox[4]

                    with self.robot_lock:
                        if front > 150 or left_sum > 100 or right_sum > 100:
                            if right_sum > left_sum:
                                l, r = 100, 150
                            else:
                                l, r = 150, 100

                            if front > 150:
                                l, r = (120, -120) if left_sum < right_sum else (-120, 120)

                            self.th[self.node_id]["motor.left.target"] = int(l)
                            self.th[self.node_id]["motor.right.target"] = int(r)
                        else:
                            self.th[self.node_id]["motor.left.target"] = 120
                            self.th[self.node_id]["motor.right.target"] = 120
                except:
                    pass

            time.sleep(0.1)

        self.stop_motors()
