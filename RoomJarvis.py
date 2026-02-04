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
LIGHT_ON_THRESHOLD = 60     
LIGHT_OFF_THRESHOLD = 40  
CHECK_DELAY = 1             

# ================== STATE VARIABLES ==================
light_is_on = False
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
    msg["Subject"] = "⚠️ stark Lab Light Detected"

    # HTML body
    html = f"""
    <html>
      <body>
        <h2 style='color:red;'>⚠️ Jarvis Alert!</h2>
        <p><strong>Light turned ON!</strong></p>
        <ul>
          <li style='color:red;'>Brightness: {brightness}</li>
          <li>Time: {time.ctime()}</li>
        </ul>
        <h3 style='color:red;'>Last 1 min logs:</h3>
        <pre>{last_min_logs}</pre>
      </body>
    </html>
    """
    msg.attach(MIMEText(html, "html"))

    # Try attaching image
    try:
        if image_path and os.path.exists(image_path):
            with open(image_path, "rb") as img_file:
                img = MIMEImage(img_file.read())
                img.add_header('Content-Disposition', 'attachment', filename=os.path.basename(image_path))
                msg.attach(img)
    except Exception as e:
        print(f"❌ Image attachment failed, sending text only. Error: {e}")

    # Send email
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        print("📧 Email sent successfully!")
    except Exception as e:
        print(f"❌ Failed to send email: {e}")

# ================== CAMERA LOOP ==================
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # Use DirectShow backend for Windows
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

        # STATE-BASED LIGHT DETECTION
        if brightness > LIGHT_ON_THRESHOLD and not light_is_on:
            light_is_on = True
            log_event(f"Light ON detected, brightness: {round(brightness,2)}")

            # Capture image if possible
            image_file = f"capture_{int(time.time())}.jpg"
            captured = cv2.imwrite(image_file, frame)
            if not captured:
                image_file = None  # fallback

            # Send email with last 1 min logs
            last_min_logs = get_last_min_logs()
            send_email_alert(round(brightness,2), last_min_logs, image_file)

        elif brightness < LIGHT_OFF_THRESHOLD and light_is_on:
            light_is_on = False
            log_event(f"Light OFF detected, brightness: {round(brightness,2)}")

        time.sleep(CHECK_DELAY)

except KeyboardInterrupt:
    print("🛑 Monitoring stopped by user.")

finally:
    cap.release()
