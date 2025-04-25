#src/ultrasonic_monitor.py
import time
import RPi.GPIO as GPIO
from speech.tts import speak_espeak
#import threading

# GPIO setup for ultrasonic sensor
TRIG_PIN = 23
ECHO_PIN = 24
GPIO.setmode(GPIO.BCM)
GPIO.setup(TRIG_PIN, GPIO.OUT)
GPIO.setup(ECHO_PIN, GPIO.IN)

def measure_distance():
    # Send 10us pulse to TRIG
    GPIO.output(TRIG_PIN, True)
    time.sleep(0.00001)
    GPIO.output(TRIG_PIN, False)

    # Wait for echo start
    start_time = time.time()
    while GPIO.input(ECHO_PIN) == 0:
        start_time = time.time()

    # Wait for echo end
    while GPIO.input(ECHO_PIN) == 1:
        end_time = time.time()

    duration = end_time - start_time
    distance_cm = (duration * 34300) / 2
    return distance_cm

def proximity_monitor(controller):
    """
    Continuously check if user is nearby using HC-SR04.
    If within 30 cm, greet user.
    """
    start_time = time.time()  # Record the application start time
    last_seen_time = start_time  # Initialize last_seen_time to the start time
    cooldown = 120  # seconds between greetings
    cooldown2 = 360  # seconds between greetings

    while True:
        try:
            distance = measure_distance()
            current_time = time.time()

            if distance < 1:
                # Trigger a different greeting if the user is very close
                speak_espeak("Hello sir, I see you are very close.", voice="en", pitch=30, speed=140)
                last_seen_time = current_time  # Update last_seen_time immediately

            if distance < 30:
                # Trigger greetings only if the cooldown has passed
                if current_time - last_seen_time > cooldown2:
                    speak_espeak("Welcome back, sir. It's been a while. Were you using the restroom?", voice="en", pitch=30, speed=140)
                if current_time - last_seen_time > cooldown:
                    speak_espeak("Hello sir, I see you are back.", voice="en", pitch=30, speed=140)

                # Reset the last_seen_time
                last_seen_time = current_time

            time.sleep(1)
        
        except Exception as e:
            print("[Ultrasonic Error]", e)
            time.sleep(1)
