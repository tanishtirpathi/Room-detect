import cv2
import numpy as np
import time
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import os

# ================== EMAIL CONFIG ==================
EMAIL_ADDRESS = "tanishtirpathi0@gmail.com"
EMAIL_PASSWORD = "hrkgmxciqlqcifqn"  # <<< PUT YOUR GMAIL APP PASSWORD HERE
SEND_TO = "sharmatanish205@gmail.com"

# ================== CAMERA CONFIG ==================
LIGHT_THRESHOLD = 30      # Brightness threshold
CHECK_DELAY = 1           # Seconds between checks
COOLDOWN_TIME = 5         # Minimum seconds between alerts if light flickers

# ================== STATE VARIABLES ==================
last_alert_time = 0
light_is_on = False       # Tracks current light state
log_file = "light_events.log"

# Ensure log file exists
if not os.path.exists(log_file):
    open(log_file, "w").close()

# ================== LOGGING FUNCTION ==================
def log_event(message):
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    log_entry = f"{timestamp} | {message}\n"
    with open(log_file, "a") as f:
        f.write(log_entry)
    print(log_entry.strip())

# ================== GET LAST 1 MIN LOGS ==================
def get_last_min_logs():
    last_min = time.time() - 60
    logs = []
    if os.path.exists(log_file):
        with open(log_file, "r") as f:
            for line in f:
                try:
                    ts_str = line.split("|")[0].strip()
                    ts = time.mktime(time.strptime(ts_str, "%Y-%m-%d %H:%M:%S"))
                    if ts >= last_min:
                        logs.append(line.strip())
                except:
                    continue
    return "\n".join(logs) if logs else "No events in last 1 min."

# ================== EMAIL FUNCTION ==================
def send_email_alert(brightness, last_min_logs, image_path=None):
    msg = MIMEMultipart()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = SEND_TO
    msg["Subject"] = "⚠️ Room Light Detected"

    html = f"""
    <html>
      <body>
        <h2 style='color:red;'>⚠️ Jarvis Alert!</h2>
        <p><strong>Light detected!</strong></p>
        <ul>
          <li style='color:green;'>Brightness: {brightness}</li>
          <li style='color:blue;'>Time: {time.ctime()}</li>
        </ul>
        <h3>Last 1 min logs:</h3>
        <pre>{last_min_logs}</pre>
      </body>
    </html>
    """
    msg.attach(MIMEText(html, "html"))

    try:
        if image_path and os.path.exists(image_path):
            with open(image_path, "rb") as img_file:
                img = MIMEImage(img_file.read())
                img.add_header('Content-Disposition', 'attachment', filename=os.path.basename(image_path))
                msg.attach(img)
    except Exception as e:
        print(f"❌ Image attachment failed, sending text only. Error: {e}")

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.set_debuglevel(0)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        print("📧 Email sent successfully!")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# ================== CAMERA LOOP ==================
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
print("📸 Monitoring started... Press CTRL+C to stop")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Camera read failed, retrying...")
            time.sleep(1)
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brightness = np.mean(gray)
        print("Brightness:", round(brightness, 2))

        current_time = time.time()

        # ---------- LIGHT DETECTION LOGIC ----------
        if brightness > LIGHT_THRESHOLD:
            if not light_is_on:
                # Light just turned ON
                if current_time - last_alert_time >= COOLDOWN_TIME:
                    light_is_on = True
                    last_alert_time = current_time

                    log_event(f"Light detected, brightness: {round(brightness,2)}")

                    image_file = f"capture_{int(time.time())}.jpg"
                    captured = cv2.imwrite(image_file, frame)
                    if not captured:
                        image_file = None

                    last_min_logs = get_last_min_logs()
                    send_email_alert(round(brightness,2), last_min_logs, image_file)
        else:
            # Light is OFF, reset state
            light_is_on = False

        time.sleep(CHECK_DELAY)

except KeyboardInterrupt:
    print("🛑 Monitoring stopped by user.")

finally:
    cap.release()
