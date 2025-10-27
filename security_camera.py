#!/usr/bin/env python3
"""
Motion-Activated Security Camera for Raspberry Pi 4
Optimized for performance and low resource usage
"""

import cv2
import numpy as np
import time
import os
import threading
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, Response, jsonify, request
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from PIL import Image, ImageDraw, ImageFont
import io
import psutil

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SecurityCamera:
    def __init__(self, config_file='config.json'):
        self.load_config(config_file)
        self.camera = None
        self.motion_detected = False
        self.recording = False
        self.recording_start_time = None
        self.fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        self.out = None
        self.motion_frames = 0
        self.last_motion_time = 0
        self.last_email_time = 0
        self.last_screenshot_time = 0
        self.motion_status = "No Motion"
        self.start_time = time.time()  # Track application start time
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True, varThreshold=50
        )
        
        # Create directories
        os.makedirs(self.config['recordings_dir'], exist_ok=True)
        os.makedirs(self.config['thumbnails_dir'], exist_ok=True)
        os.makedirs('screenshots', exist_ok=True)
        
    def load_config(self, config_file):
        """Load configuration from JSON file"""
        default_config = {
            "camera_index": 0,
            "resolution": [640, 480],
            "fps": 15,
            "motion_threshold": 5000,
            "motion_frames_threshold": 5,
            "recording_duration": 10,
            "cooldown_period": 5,
            "recordings_dir": "recordings",
            "thumbnails_dir": "thumbnails",
            "web_port": 5000,
            "sensitivity": 0.3,
            "email": {
                "enabled": False,
                "smtp_server": "smtp.gmail.com",
                "smtp_port": 587,
                "username": "",
                "password": "",
                "recipient": "",
                "send_motion_alerts": True,
                "send_no_motion_alerts": False,
                "motion_cooldown": 300
            },
            "screenshot_interval": 30
        }
        
        try:
            with open(config_file, 'r') as f:
                self.config = {**default_config, **json.load(f)}
        except FileNotFoundError:
            self.config = default_config
            self.save_config()
            
    def save_config(self):
        """Save current configuration to file"""
        with open('config.json', 'w') as f:
            json.dump(self.config, f, indent=4)
    
    def send_email(self, subject, body, image_path=None):
        """Send email notification with optional image attachment"""
        if not self.config.get('email', {}).get('enabled', False):
            return False
            
        try:
            email_config = self.config.get('email', {})
            if not email_config.get('username') or not email_config.get('recipient'):
                logger.warning("Email configuration incomplete - missing username or recipient")
                return False
                
            msg = MIMEMultipart()
            msg['From'] = email_config['username']
            msg['To'] = email_config['recipient']
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach image if provided
            if image_path and os.path.exists(image_path):
                with open(image_path, 'rb') as f:
                    img_data = f.read()
                    image = MIMEImage(img_data)
                    image.add_header('Content-Disposition', 
                                   f'attachment; filename={os.path.basename(image_path)}')
                    msg.attach(image)
            
            # Send email
            server = smtplib.SMTP(email_config.get('smtp_server', 'smtp.gmail.com'), 
                                email_config.get('smtp_port', 587))
            server.starttls()
            server.login(email_config['username'], 
                        email_config['password'])
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email sent: {subject}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def add_overlay(self, frame, motion_detected, timestamp=None):
        """Add overlay text to frame showing motion status and timestamp"""
        if timestamp is None:
            timestamp = datetime.now()
        
        # Convert frame to PIL Image for better text rendering
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(frame_rgb)
        draw = ImageDraw.Draw(pil_image)
        
        # Try to use a font, fallback to default if not available
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        except:
            try:
                font = ImageFont.truetype("arial.ttf", 20)
            except:
                font = ImageFont.load_default()
        
        # Prepare overlay text
        status_text = "MOTION DETECTED" if motion_detected else "NO MOTION"
        time_text = timestamp.strftime("%Y-%m-%d %H:%M:%S")
        
        # Get text dimensions
        status_bbox = draw.textbbox((0, 0), status_text, font=font)
        time_bbox = draw.textbbox((0, 0), time_text, font=font)
        
        status_width = status_bbox[2] - status_bbox[0]
        status_height = status_bbox[3] - status_bbox[1]
        time_width = time_bbox[2] - time_bbox[0]
        time_height = time_bbox[3] - time_bbox[1]
        
        # Draw background rectangles
        padding = 5
        draw.rectangle([10, 10, 10 + status_width + 2*padding, 10 + status_height + 2*padding], 
                      fill=(0, 0, 0, 128))
        draw.rectangle([10, 10 + status_height + 2*padding + 5, 
                       10 + time_width + 2*padding, 
                       10 + status_height + 2*padding + 5 + time_height + 2*padding], 
                      fill=(0, 0, 0, 128))
        
        # Draw text
        color = (0, 255, 0) if motion_detected else (255, 255, 255)
        draw.text((10 + padding, 10 + padding), status_text, font=font, fill=color)
        draw.text((10 + padding, 10 + status_height + 2*padding + 5 + padding), 
                 time_text, font=font, fill=(255, 255, 255))
        
        # Convert back to OpenCV format
        frame_with_overlay = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
        return frame_with_overlay
    
    def capture_screenshot(self, frame, motion_detected):
        """Capture screenshot with overlay"""
        timestamp = datetime.now()
        filename = f"screenshot_{timestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join('screenshots', filename)
        
        # Add overlay to frame
        frame_with_overlay = self.add_overlay(frame, motion_detected, timestamp)
        
        # Save screenshot
        cv2.imwrite(filepath, frame_with_overlay)
        logger.info(f"Screenshot saved: {filename}")
        return filepath
    
    def initialize_camera(self):
        """Initialize camera with optimized settings for Pi 4"""
        try:
            logger.info("Initializing camera...")
            self.camera = cv2.VideoCapture(self.config['camera_index'])
            if not self.camera.isOpened():
                raise Exception("Cannot open camera")
            
            # Set camera properties quickly
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.config['resolution'][0])
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config['resolution'][1])
            self.camera.set(cv2.CAP_PROP_FPS, self.config['fps'])
            self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for lower latency
            
            # Test camera with a quick frame capture
            ret, frame = self.camera.read()
            if not ret:
                raise Exception("Camera test frame capture failed")
            
            logger.info(f"Camera initialized: {self.config['resolution'][0]}x{self.config['resolution'][1]} @ {self.config['fps']}fps")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize camera: {e}")
            return False
    
    def detect_motion(self, frame):
        """Detect motion using background subtraction"""
        # Apply Gaussian blur to reduce noise
        blurred = cv2.GaussianBlur(frame, (21, 21), 0)
        
        # Apply background subtraction
        fg_mask = self.background_subtractor.apply(blurred)
        
        # Apply morphological operations to clean up the mask
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        motion_area = 0
        for contour in contours:
            if cv2.contourArea(contour) > self.config['motion_threshold']:
                motion_area += cv2.contourArea(contour)
                # Draw bounding box around motion
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
        
        return motion_area > self.config['motion_threshold'], frame
    
    def start_recording(self):
        """Start recording video"""
        if not self.recording:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"motion_{timestamp}.mp4"
            filepath = os.path.join(self.config['recordings_dir'], filename)
            
            self.out = cv2.VideoWriter(
                filepath, self.fourcc, self.config['fps'], 
                tuple(self.config['resolution'])
            )
            self.recording = True
            self.recording_start_time = time.time()
            logger.info(f"Started recording: {filename}")
    
    def stop_recording(self):
        """Stop recording video"""
        if self.recording and self.out:
            self.out.release()
            self.recording = False
            self.recording_start_time = None
            logger.info("Stopped recording")
    
    def create_thumbnail(self, frame):
        """Create thumbnail of the frame"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        thumbnail_path = os.path.join(self.config['thumbnails_dir'], f"thumb_{timestamp}.jpg")
        cv2.imwrite(thumbnail_path, frame)
        return thumbnail_path
    
    def process_frame(self, frame):
        """Process frame for motion detection and recording"""
        current_time = time.time()
        
        # Detect motion
        motion_detected, processed_frame = self.detect_motion(frame)
        
        # Update motion status
        if motion_detected:
            self.motion_frames += 1
            self.last_motion_time = current_time
            self.motion_status = "Motion Detected"
            
            # Start recording if motion detected for enough frames
            if self.motion_frames >= self.config['motion_frames_threshold'] and not self.recording:
                self.start_recording()
                self.create_thumbnail(frame)
            
            # Capture screenshot for motion (more frequent than emails)
            screenshot_interval = self.config.get('screenshot_interval', 30)
            if current_time - self.last_screenshot_time > screenshot_interval:
                screenshot_path = self.capture_screenshot(frame, True)
                self.last_screenshot_time = current_time
                
                # Send email notification for motion (less frequent)
                if (self.config.get('email', {}).get('enabled', False) and 
                    self.config.get('email', {}).get('send_motion_alerts', False) and
                    current_time - self.last_email_time > self.config.get('email', {}).get('motion_cooldown', 300)):
                    
                    subject = "🚨 Motion Detected - Security Camera Alert"
                    body = f"Motion has been detected by your security camera at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}.\n\nPlease check the attached screenshot."
                    
                    if self.send_email(subject, body, screenshot_path):
                        self.last_email_time = current_time
        else:
            self.motion_frames = 0
            self.motion_status = "No Motion"
            
            # Send no-motion email if enabled (less frequent)
            if (self.config.get('email', {}).get('enabled', False) and 
                self.config.get('email', {}).get('send_no_motion_alerts', False) and
                current_time - self.last_motion_time > 300 and  # 5 minutes of no motion
                current_time - self.last_email_time > 1800):  # 30 minutes cooldown
                
                screenshot_path = self.capture_screenshot(frame, False)
                subject = "✅ No Motion - Security Camera Status"
                body = f"No motion detected for 5+ minutes. System is monitoring at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}."
                
                if self.send_email(subject, body, screenshot_path):
                    self.last_email_time = current_time
        
        # Add overlay to processed frame
        processed_frame = self.add_overlay(processed_frame, motion_detected)
        
        # Record frame if recording (with overlay)
        if self.recording and self.out:
            self.out.write(processed_frame)
            
            # Stop recording after duration or if no motion for cooldown period
            if (current_time - self.recording_start_time > self.config['recording_duration'] or
                current_time - self.last_motion_time > self.config['cooldown_period']):
                self.stop_recording()
        
        return processed_frame
    
    def get_frame(self):
        """Get current frame from camera"""
        if self.camera is None:
            return None
            
        ret, frame = self.camera.read()
        if not ret:
            return None
            
        return self.process_frame(frame)
    
    def get_uptime(self):
        """Get system uptime and application uptime"""
        try:
            # Get system uptime
            boot_time = psutil.boot_time()
            system_uptime = time.time() - boot_time
            
            # Get application uptime
            app_uptime = time.time() - self.start_time
            
            # Format uptime strings
            def format_uptime(seconds):
                days = int(seconds // 86400)
                hours = int((seconds % 86400) // 3600)
                minutes = int((seconds % 3600) // 60)
                seconds = int(seconds % 60)
                
                if days > 0:
                    return f"{days}d {hours}h {minutes}m"
                elif hours > 0:
                    return f"{hours}h {minutes}m {seconds}s"
                else:
                    return f"{minutes}m {seconds}s"
            
            return {
                'system': format_uptime(system_uptime),
                'application': format_uptime(app_uptime),
                'system_seconds': int(system_uptime),
                'app_seconds': int(app_uptime)
            }
        except Exception as e:
            logger.error(f"Failed to get uptime: {e}")
            return {
                'system': 'Unknown',
                'application': 'Unknown',
                'system_seconds': 0,
                'app_seconds': 0
            }
    
    def cleanup(self):
        """Clean up resources"""
        if self.recording:
            self.stop_recording()
        if self.camera:
            self.camera.release()
        cv2.destroyAllWindows()

# Flask web interface
app = Flask(__name__, template_folder='templates')
camera_instance = None

def generate_frames():
    """Generate frames for video streaming"""
    global camera_instance
    while True:
        frame = camera_instance.get_frame()
        if frame is not None:
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ret:
                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(1/30)  # Limit to 30 FPS for web streaming

@app.route('/')
def index():
    """Main web interface"""
    return render_template('index.html')

@app.route('/test')
def test():
    """Test route to verify Flask is working"""
    return jsonify({'status': 'Flask server is running!', 'camera_initialized': camera_instance is not None})

@app.route('/video_feed')
def video_feed():
    """Video streaming route"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
def status():
    """Get camera status"""
    global camera_instance
    uptime_info = camera_instance.get_uptime()
    return jsonify({
        'motion_detected': camera_instance.motion_detected,
        'motion_status': camera_instance.motion_status,
        'recording': camera_instance.recording,
        'uptime': uptime_info['application'],
        'system_uptime': uptime_info['system'],
        'uptime_seconds': uptime_info['app_seconds'],
        'config': camera_instance.config
    })

@app.route('/config', methods=['GET', 'POST'])
def config():
    """Get or update configuration"""
    global camera_instance
    if request.method == 'POST':
        new_config = request.json
        camera_instance.config.update(new_config)
        camera_instance.save_config()
        return jsonify({'status': 'success'})
    return jsonify(camera_instance.config)

@app.route('/recordings')
def recordings():
    """List recorded videos"""
    recordings_dir = camera_instance.config['recordings_dir']
    thumbnails_dir = camera_instance.config['thumbnails_dir']
    files = []
    for filename in os.listdir(recordings_dir):
        if filename.endswith('.mp4'):
            filepath = os.path.join(recordings_dir, filename)
            stat = os.stat(filepath)
            
            # Check if thumbnail exists
            thumbnail_name = filename.replace('.mp4', '.jpg').replace('motion_', 'thumb_')
            thumbnail_path = os.path.join(thumbnails_dir, thumbnail_name)
            has_thumbnail = os.path.exists(thumbnail_path)
            
            files.append({
                'name': filename,
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'thumbnail': thumbnail_name if has_thumbnail else None
            })
    return jsonify(sorted(files, key=lambda x: x['created'], reverse=True))

@app.route('/screenshots')
def screenshots():
    """List captured screenshots"""
    screenshots_dir = 'screenshots'
    files = []
    if os.path.exists(screenshots_dir):
        for filename in os.listdir(screenshots_dir):
            if filename.endswith('.jpg'):
                filepath = os.path.join(screenshots_dir, filename)
                stat = os.stat(filepath)
                files.append({
                    'name': filename,
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_ctime).isoformat()
                })
    return jsonify(sorted(files, key=lambda x: x['created'], reverse=True))

@app.route('/screenshot/<filename>')
def get_screenshot(filename):
    """Serve screenshot image"""
    from flask import send_file
    filepath = os.path.join('screenshots', filename)
    if os.path.exists(filepath):
        return send_file(filepath, mimetype='image/jpeg')
    return "Screenshot not found", 404

@app.route('/recording/<filename>')
def get_recording(filename):
    """Serve video recording"""
    from flask import send_file
    recordings_dir = camera_instance.config['recordings_dir']
    filepath = os.path.join(recordings_dir, filename)
    if os.path.exists(filepath):
        return send_file(filepath, mimetype='video/mp4')
    return "Recording not found", 404

@app.route('/thumbnail/<filename>')
def get_thumbnail(filename):
    """Serve thumbnail image"""
    from flask import send_file
    thumbnails_dir = camera_instance.config['thumbnails_dir']
    filepath = os.path.join(thumbnails_dir, filename)
    if os.path.exists(filepath):
        return send_file(filepath, mimetype='image/jpeg')
    return "Thumbnail not found", 404

def main():
    """Main function"""
    global camera_instance
    
    print("🔒 Security Camera System Starting...")
    print("=" * 50)
    
    # Initialize camera
    print("📷 Initializing camera...")
    camera_instance = SecurityCamera()
    if not camera_instance.initialize_camera():
        print("❌ Failed to initialize camera. Exiting.")
        return
    
    print("✅ Camera ready!")
    print("🌐 Starting web server...")
    
    try:
        # Start Flask app
        print(f"🌐 Web interface starting on port {camera_instance.config['web_port']}")
        print(f"📱 Access at: http://localhost:{camera_instance.config['web_port']}")
        print("⏹️  Press Ctrl+C to stop")
        print("=" * 50)
        
        app.run(host='0.0.0.0', port=camera_instance.config['web_port'], 
                debug=False, threaded=True)
    except Exception as e:
        print(f"❌ Error starting web server: {e}")
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        camera_instance.cleanup()

if __name__ == "__main__":
    main()
