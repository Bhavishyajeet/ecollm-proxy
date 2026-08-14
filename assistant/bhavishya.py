import pyttsx3  # pip install pyttsx3
import requests
import speech_recognition as sr  # pip install speechRecognition
import datetime
import wikipedia  # pip install wikipedia
import webbrowser
import os
import smtplib
import getpass
import time
import re
import psutil  # pip install psutil
import threading 
import pyautogui # pip install pyautogui
import subprocess
import urllib.parse
import queue
import sys

# Global configuration states for persistence
CURRENT_VOICE_INDEX = 0
CURRENT_VOLUME = 1.0  # Range: 0.0 to 1.0
WAKE_WORD = "bhavishya" # Define your custom assistant activation name here

# Central queue to hold incoming text commands from any source
command_queue = queue.Queue()

def speak(audio):
    global CURRENT_VOICE_INDEX, CURRENT_VOLUME
    print(f"Bhavishya: {audio}") 
    try:
        engine = pyttsx3.init('sapi5')
    except Exception:
        engine = pyttsx3.init()
        
    try:
        voices = engine.getProperty('voices')
        if voices:
            idx = CURRENT_VOICE_INDEX % len(voices)
            engine.setProperty('voice', voices[idx].id)
        
        engine.setProperty('volume', CURRENT_VOLUME)
        engine.say(audio)
        engine.runAndWait()
        engine.stop()  
    except Exception as e:
        print(f"[Audio Error]: Playback failed: {e}")

def wishMe():
    hour = int(datetime.datetime.now().hour)
    if hour >= 0 and hour < 12:
        speak("Good Morning!")
    elif hour >= 12 and hour < 18:
        speak("Good Afternoon!")   
    else:
        speak("Good Evening!")

    time.sleep(0.4)  
    speak("System stands ready. Say my name to wake me up, Sir.")       

def takeCommand():
    """Captures a quick voice clip when explicitly requested by a sub-prompt or wake event."""
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("\nListening for your request...")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source, duration=0.6) 
        audio = r.listen(source)

    try:
        print("Recognizing request...")    
        query = r.recognize_google(audio, language='en-in')
        print(f"User said: {query}\n")
    except Exception:
        return "none"
    return query

def sendEmail(to, content):
    MY_EMAIL = "YOUR_EMAIL_HERE@gmail.com"
    MY_PASSWORD = "YOUR_GOOGLE_APP_PASSWORD_HERE" 
    
    if MY_EMAIL == "YOUR_EMAIL_HERE@gmail.com":
        speak("Email transmission failed. Please enter your real credentials into the script source code, Sir.")
        return

    server = smtplib.SMTP('://gmail.com', 587)
    server.ehlo()
    server.starttls()
    server.login(MY_EMAIL, MY_PASSWORD)
    server.sendmail(MY_EMAIL, to, content)
    server.close()

def background_reminder(wait_seconds, text):
    time.sleep(wait_seconds)
    speak(f"Alert! Sir, you asked me to remind you: {text}")
ECOLLM_API_URL = "http://127.0.0.1:8000/chat"

def ask_ecollm(query):
    """
    Forwards an unmatched query to the EcoLLM-Proxy gateway.
    Returns (answer, source) on success, or (None, None) if the gateway
    is unreachable (e.g. the server isn't running).
    """
    try:
        response = requests.post(ECOLLM_API_URL, json={"prompt": query}, timeout=15)
        response.raise_for_status()
        data = response.json()
        return data.get("answer"), data.get("source")
    except requests.exceptions.RequestException as e:
        print(f"[EcoLLM-Proxy Error]: {e}")
        return None, None

def keyboard_input_thread():
    """Constantly watches the terminal for typed inputs. Typing bypasses wake words completely."""
    while True:
        typed_text = sys.stdin.readline().strip()
        if typed_text:
            command_queue.put(typed_text)

def voice_wake_word_thread():
    """Listens continuously in the background. Only passes text to the queue when the wake word is called."""
    r = sr.Recognizer()
    while True:
        with sr.Microphone() as source:
            # Short, fast listening frame to catch the wake word efficiently
            r.pause_threshold = 0.8
            r.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = r.listen(source, timeout=5, phrase_time_limit=3)
                print("[Voice Thread Debug]: Audio captured, attempting recognition...")
                raw_speech = r.recognize_google(audio, language='en-in').lower()
                print(f"[Voice Thread Debug]: Recognized as: '{raw_speech}'")
                
                # Check if your name was stated in the recorded audio frame
                if WAKE_WORD in raw_speech:
                    print(f"\n[Wake Event Detected]: Hearing '{raw_speech}' triggered wake thread.")
                    speak("Yes, Sir? How can I help you?")
                    
                    # Wake-word matched! Now instantly grab the actual command instruction
                    actual_command = takeCommand()
                    if actual_command != "none":
                        command_queue.put(actual_command)
            except Exception as e:
                print(f"[Voice Thread Debug]: {type(e).__name__}: {e}")
                continue
if __name__ == "__main__":
    wishMe()
    username = getpass.getuser()
    
    # Start the keyboard listening thread as a background daemon
    kb_thread = threading.Thread(target=keyboard_input_thread, daemon=True)
    kb_thread.start()
    
    # Start the voice wake word thread as a background daemon
    v_thread = threading.Thread(target=voice_wake_word_thread, daemon=True)
    v_thread.start()
    
    print("\n[System Ready]: Type a command or say 'Bhavishya' out loud.")
    
    while True:
        try:
            # Fetch a command from the queue (fed by typing or a verified voice wake-event)
            query = command_queue.get(timeout=1).lower()
        except queue.Empty:
            continue

        if 'none' in query:
            continue

        # 1. Wikipedia Search
        if 'wikipedia' in query:
            speak('Searching Wikipedia now, Sir. Please wait a moment.')
            query = query.replace("wikipedia", "").strip()
            try:
                results = wikipedia.summary(query, sentences=2)
                speak("According to Wikipedia data:")
                speak(results)
            except Exception:
                speak("I am sorry, Sir. I could not find any matching results on Wikipedia.")

        # 2. Web Browsing
        elif 'open youtube' in query:
            speak("Opening YouTube now, Sir. Enjoy your videos.")
            webbrowser.open("https://youtube.com")

        elif 'open google' in query:
            speak("Opening Google search engine, Sir.")
            webbrowser.open("https://google.com")

        elif 'open stackoverflow' in query:
            speak("Opening Stack Overflow for you, Sir. Happy coding.")
            webbrowser.open("https://stackoverflow.com")   

        # 3. Local System Music
        elif 'play music' in query:
            speak("Accessing your system music directory, Sir.")
            music_dir = f'C:\\Users\\{username}\\Music'
            if os.path.exists(music_dir):
                songs = [f for f in os.listdir(music_dir) if f.endswith(('.mp3', '.wav'))]
                if songs:
                    speak("Playing music from your local folder now, Sir.")
                    os.startfile(os.path.join(music_dir, songs))  
                else:
                    speak("Your music folder is currently empty, Sir.")
            else:
                speak("I am unable to find your standard system music directory path.")

        # 4. Get System Time
        elif 'the time' in query:
            strTime = datetime.datetime.now().strftime("%I:%M %p")    
            speak(f"Sir, the current time is {strTime}")

        # 5. Open VS Code 
        elif 'open code' in query:
            speak("Launching Visual Studio Code executable file, Sir.")
            codePath = f"C:\\Users\\{username}\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
            if os.path.exists(codePath):
                os.startfile(codePath)
            else:
                speak("Visual Studio Code executable path was not found on your local storage drive.")

        # 6. Email Setup
        elif 'email to' in query:
            try:
                speak("What message should I include in the email, Sir?")
                try:
                    content = command_queue.get(timeout=10)
                except queue.Empty:
                    content = "none"

                if content != "none":
                    to = "Sender Email Address"   
                    speak("Understood. Processing your email transmission request...")
                    sendEmail(to, content)
                    time.sleep(0.3) 
                    speak("Your email has been sent successfully, Sir!")
                else:
                    speak("I didn't catch the email contents. The transmission has been canceled.")
            except Exception as e:
                print(f"[Email Error]: {e}")
                speak("I am unable to complete this email transmission right now.")

        # 7. System Hardware Check
        elif 'system status' in query or 'battery' in query or 'cpu' in query:
            battery = psutil.sensors_battery()
            cpu_usage = psutil.cpu_percent()
            
            status_report = f"System core diagnostics read CPU usage at {cpu_usage} percent."
            if battery:
                status_report += f" Your battery level is currently at {battery.percent} percent."
                if battery.power_plugged:
                    status_report += " The charging cable is currently connected."
                else:
                    status_report += " Running on battery reserve power."
            speak(status_report)

        # 8. Quick Reminder Setup
        elif 'set a reminder' in query or 'remind me' in query:
            speak("What should I remind you about, Sir?")
            try:
                reminder_text = command_queue.get(timeout=10)
            except queue.Empty:
                reminder_text = "none"

            if reminder_text != "none":
                speak("What is the timeframe for this alert, Sir?")
                try:
                    time_query = command_queue.get(timeout=10).lower()
                except queue.Empty:
                    time_query = "none"
                
                total_seconds = 0
                hours_match = re.search(r'(\d+)\s*(hour|hr)', time_query)
                minutes_match = re.search(r'(\d+)\s*(minute|min)', time_query)
                seconds_match = re.search(r'(\d+)\s*(second|sec)', time_query)
                
                if hours_match:
                    total_seconds += int(hours_match.group(1)) * 3600
                if minutes_match:
                    total_seconds += int(minutes_match.group(1)) * 60
                if seconds_match:
                    total_seconds += int(seconds_match.group(1))
                
                if total_seconds == 0 and time_query != "none":
                    fallback_digits = re.findall(r'\d+', time_query)
                    if fallback_digits:
                        total_seconds = int(fallback_digits) * 60  
                
                if total_seconds > 0:
                    speak(f"Setting background reminder for your requested timeframe, Sir.")
                    reminder_thread = threading.Thread(
                        target=background_reminder, 
                        args=(total_seconds, reminder_text),
                        daemon=True
                    )
                    reminder_thread.start()
                else:
                    speak("I could not identify the timeframe framework clearly. Reminder aborted, Sir.")

        # 9. Dynamic Voice & Volume Control Adjustment Rules
        elif 'change voice' in query or 'switch voice' in query:
            CURRENT_VOICE_INDEX += 1
            speak("Voice modulation profile updated. How do I sound now, Sir?")

        elif 'increase volume' in query:
            CURRENT_VOLUME = min(1.0, CURRENT_VOLUME + 0.2)
            speak(f"Volume increased to {int(CURRENT_VOLUME * 100)} percent, Sir.")

        elif 'decrease volume' in query:
            CURRENT_VOLUME = max(0.0, CURRENT_VOLUME - 0.2)
            speak(f"Volume decreased to {int(CURRENT_VOLUME * 100)} percent, Sir.")

        elif 'change volume to' in query or 'set volume to' in query:
            digits = re.findall(r'\d+', query)
            if digits:
                target_percent = int(digits)
                target_percent = max(0, min(100, target_percent))
                CURRENT_VOLUME = target_percent / 100.0
                speak(f"System speech volume set to {target_percent} percent, Sir.")
            else:
                speak("I could not determine the target volume value from your query.")

        # 10. Safety System Exit Command
        elif 'exit' in query or 'stop' in query or 'quit' in query or 'goodbye' in query:
            speak("Closing down all background automation routines. Goodbye Sir. Have a truly wonderful day!")
            time.sleep(1.0) 
            os._exit(0) 
        
        # 11. Controlling Windows
        elif 'minimize windows' in query or 'minimise windows' in query:
            speak("Minimizing all active windows, Sir.")
            pyautogui.hotkey('win', 'd')

        elif 'take a screenshot' in query :
            speak("Capturing current display space...")
            ss_path = f"screenshot_{int(time.time())}.png"
            pyautogui.screenshot(ss_path)
            speak("Image file created and saved into your project folder.")

        # 12. Snapshots and Scratchpad Notes
        elif 'write a note' in query:
            speak("What should I record in your scratchpad, Sir?")
            try:
                note_content = command_queue.get(timeout=10)
            except queue.Empty:
                note_content = "none"

            if note_content != "none":
                with open("bhavishya_notes.txt", "a") as f:
                    f.write(f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}] {note_content}\n")
                speak("I have securely saved that statement to your local text file.")

        elif 'open camera' in query:
            speak("Initializing system camera interface...")
            subprocess.run('start microsoft.windows.camera:', shell=True)

# 13. EcoLLM-Proxy fallback (with Google search as backup if gateway is down)
        else:
            speak("Let me think about that for a moment, Sir.")
            answer, source = ask_ecollm(query)

            if answer:
                speak(answer)
                print(f"[EcoLLM-Proxy]: source={source}")
            else:
                clean_search = query.replace("search", "").replace("google", "").strip()
                if not clean_search:
                    speak("I am sorry, Sir. I didn't catch an explicit search request.")
                    continue

                speak(f"I could not reach my reasoning gateway. Searching Google for '{clean_search}' instead, Sir.")
                safe_search_query = urllib.parse.quote_plus(clean_search)
                webbrowser.open(f"https://google.com/search?q={safe_search_query}")