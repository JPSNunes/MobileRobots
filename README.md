# Thymio Visual Security System

This project transforms a **Thymio II** robot into an intelligent security and surveillance agent. By leveraging a distributed architecture, it offloads heavy processing to a host computer, enabling advanced features like **Real-time Object Detection (YOLO11)**, **Voice Control**, and **Visual Tracking ("Smart Follow")**.

## Features

* **Visual Perception:** Uses **YOLO11n** to detect objects (People, Bottles, Phones, etc.) in real-time.
* **Smart Follow:** Select a target by voice (e.g., *"Follow red bottle"*) and the robot will autonomous track and follow it using visual feedback.
* **Voice Control:** Control navigation and modes using natural language commands via the host's microphone.
* **Web Interface:** Live video feed with detection bounding boxes and system status accessible via a browser.
* **Patrol Mode:** Autonomous obstacle avoidance using Thymio's proximity sensors.

## Hardware Requirements

1.  **Thymio II Robot** (with USB Wireless Dongle).
2.  **Host Computer** (PC/Laptop) with Python installed.
3.  **Smartphone** (Android/iOS) to act as the IP Camera.
4.  **Wi-Fi Network:** The computer and the smartphone must be connected to the **same network**.

## Installation

1.  **Install Dependencies:**
    Make sure you have Python 3.8+ installed. Install the required libraries:
    ```bash
    pip install flask opencv-python numpy ultralytics SpeechRecognition pyaudio thymiodirect keyboard requests
    ```
    *(Note: On Linux, you might need to install `portaudio` via apt for PyAudio to work).*

## IP Camera Configuration (Important)

This project relies on a smartphone to capture video. You must set up an IP Camera app before running the code.

1.  **Download an App:**
    * **Android:** We recommend **"IP Webcam"** (by Pavel Khlebovich). The code is optimized for its MJPEG/snapshot structure (`/shot.jpg`).
    * **iOS:** Any app that provides a local URL for a static image snapshot (e.g., `http://IP:PORT/shot.jpg`) or MJPEG stream.

2.  **Start the Server:**
    * Open the app on your phone and start the server ("Start Server").
    * Note the IP address and Port displayed on the screen (e.g., `192.168.1.186:8080`).

3.  **Update the Code:**
    * Open the file `server.py`.
    * Locate **line 8**:
        ```python
        IPCAM_URL = "[http://192.168.1.186:8080/shot.jpg](http://192.168.1.186:8080/shot.jpg)"
        ```
    * **Replace** the IP address with the one displayed on your phone application.

## How to Run

1.  Connect the Thymio USB dongle to your computer.
2.  Ensure your phone is streaming video and the IP is updated in the code.
3.  Run the main server:
    ```bash
    python server.py
    ```
4.  Wait for the message: `Sistemas prontos!` (Systems ready).
5.  Open your web browser and go to:
    `http://localhost:5000`

## Voice Commands

The system listens continuously. Try saying:

* **Navigation:** *"Forward"*, *"Back"*, *"Left"*, *"Right"*, *"Stop"*.
* **Modes:**
    * *"Patrol"* (Autonomous wandering).
    * *"Follow [Color] [Object]"* (e.g., *"Follow red bottle"*, *"Follow person"*).
    * *"Red"* (Alert simulation).

## Project Structure

* `server.py`: Main entry point. Runs the Flask web server and orchestrates the threads.
* `camera_vision.py`: Handles image fetching from the IP Camera and YOLO11 detection logic.
* `robot_control.py`: Manages the Thymio connection (`thymiodirect`), PID/Zone logic, and motor commands.
* `templates/index.html`: The web dashboard interface.

## Troubleshooting

* **Video Lag:** Reduce the resolution in your IP Webcam app settings.
* **Robot not moving:** Ensure the Thymio is turned on and the USB dongle is successfully paired (green light static).
* **"Microphone not found":** Check your default recording device in your OS settings.

## Authors

* **Group 6**
* **Afonso Almeida** (fc59810)
* **João Nunes** (fc59806)
* *Faculty of Sciences, University of Lisbon (2025)*