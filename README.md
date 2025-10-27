# 🔒 Raspberry Pi Security Camera System

<div align="center">

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green.svg)
![Flask](https://img.shields.io/badge/Flask-2.3+-red.svg)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-4-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

**Motion-activated security camera system optimized for Raspberry Pi 4 with web interface and email notifications**

[Features](#-features) • [Installation](#-installation) • [Configuration](#-configuration) • [Usage](#-usage) • [API](#-api) • [Contributing](#-contributing)

</div>

---

## 📋 Table of Contents

- [Features](#-features)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Web Interface](#-web-interface)
- [API Endpoints](#-api-endpoints)
- [File Structure](#-file-structure)
- [Troubleshooting](#-troubleshooting)
- [Performance Tips](#-performance-tips)
- [Contributing](#-contributing)
- [License](#-license)

## ✨ Features

### 🎥 Core Functionality
- **Motion Detection**: Advanced background subtraction algorithm with configurable sensitivity
- **Automatic Recording**: Records video when motion is detected for specified duration
- **Live Streaming**: Real-time video feed accessible via web browser
- **Screenshot Capture**: Automatic screenshots with motion status overlay
- **Thumbnail Generation**: Quick preview thumbnails for recorded videos

### 🌐 Web Interface
- **Responsive Design**: Works on desktop, tablet, and mobile devices
- **Real-time Status**: Live motion detection status and system uptime
- **Configuration Panel**: Adjust settings without restarting the system
- **Media Gallery**: Browse and download recordings and screenshots
- **Email Settings**: Configure SMTP settings directly from the web interface

### 📧 Notifications
- **Email Alerts**: Motion detection notifications with screenshot attachments
- **SMTP Support**: Compatible with Gmail, Outlook, and other email providers
- **Configurable Cooldown**: Prevent email spam with intelligent timing
- **Status Updates**: Optional "no motion" notifications for system monitoring

### ⚡ Performance Optimized
- **Raspberry Pi 4 Optimized**: Efficient resource usage for single-board computers
- **Low Latency**: Minimal buffer settings for real-time performance
- **Background Processing**: Non-blocking motion detection and recording
- **Memory Efficient**: Optimized image processing and storage management


## 🚀 Installation

### Prerequisites

- **Raspberry Pi 4** (recommended) or compatible single-board computer
- **USB Camera** or **Raspberry Pi Camera Module**
- **Python 3.8+**
- **Raspberry Pi OS** (or compatible Linux distribution)

### Quick Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/raspberry-pi-security-camera.git
   cd raspberry-pi-security-camera
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your camera**
   ```bash
   # For USB cameras, ensure they're detected
   ls /dev/video*
   
   # For Pi Camera Module, enable it in raspi-config
   sudo raspi-config
   # Navigate to: Interface Options > Camera > Enable
   ```

4. **Run the application**
   ```bash
   python security_camera.py
   ```

5. **Access the web interface**
   ```
   http://your-pi-ip-address:5000
   ```

### Detailed Installation

<details>
<summary>Click to expand detailed installation steps</summary>

#### 1. System Setup
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required system packages
sudo apt install -y python3-pip python3-venv git

# Install OpenCV dependencies
sudo apt install -y libopencv-dev python3-opencv
```

#### 2. Python Environment
```bash
# Create virtual environment
python3 -m venv security_camera_env
source security_camera_env/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

#### 3. Camera Configuration
```bash
# Test camera detection
v4l2-ctl --list-devices

# For Pi Camera Module
sudo raspi-config
# Enable camera interface
```

#### 4. Service Setup (Optional)
```bash
# Create systemd service for auto-start
sudo nano /etc/systemd/system/security-camera.service
```

```ini
[Unit]
Description=Security Camera Service
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/raspberry-pi-security-camera
ExecStart=/home/pi/security_camera_env/bin/python security_camera.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable security-camera.service
sudo systemctl start security-camera.service
```

</details>

## ⚙️ Configuration

The system uses a JSON configuration file (`config.json`) that's automatically created on first run.

### Basic Configuration

```json
{
    "camera_index": 0,
    "resolution": [640, 480],
    "fps": 15,
    "motion_threshold": 5000,
    "motion_frames_threshold": 5,
    "recording_duration": 10,
    "cooldown_period": 5,
    "web_port": 5000,
    "sensitivity": 0.3
}
```

### Email Configuration

```json
{
    "email": {
        "enabled": true,
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587,
        "username": "your-email@gmail.com",
        "password": "your-app-password",
        "recipient": "recipient@example.com",
        "send_motion_alerts": true,
        "send_no_motion_alerts": false,
        "motion_cooldown": 300
    }
}
```

### Configuration Parameters

| Parameter | Description | Default | Range |
|-----------|-------------|---------|-------|
| `camera_index` | Camera device index | 0 | 0-9 |
| `resolution` | Video resolution [width, height] | [640, 480] | Various |
| `fps` | Frames per second | 15 | 5-30 |
| `motion_threshold` | Motion detection sensitivity | 5000 | 1000-10000 |
| `motion_frames_threshold` | Frames needed to trigger recording | 5 | 1-10 |
| `recording_duration` | Recording length in seconds | 10 | 5-60 |
| `cooldown_period` | Cooldown between recordings | 5 | 1-30 |
| `sensitivity` | Motion sensitivity multiplier | 0.3 | 0.1-1.0 |
| `screenshot_interval` | Screenshot capture interval | 30 | 5-300 |

## 🎮 Usage

### Starting the System

```bash
# Basic start
python security_camera.py

# With custom config
python security_camera.py --config custom_config.json

# Background mode
nohup python security_camera.py > camera.log 2>&1 &
```

### Web Interface Access

1. **Local Access**: `http://localhost:5000`
2. **Network Access**: `http://YOUR_PI_IP:5000`
3. **Find your Pi's IP**: `hostname -I`

### Manual Controls

- **Start/Stop Recording**: Use the web interface buttons
- **Download Media**: Click download buttons in the web interface
- **Adjust Settings**: Modify configuration in real-time via web interface

## 🌐 Web Interface

The web interface provides a comprehensive dashboard for monitoring and controlling your security camera system.

### Dashboard Features

- **Live Video Feed**: Real-time camera stream with motion detection overlay
- **Status Indicators**: Visual indicators for live, recording, and motion states
- **System Statistics**: Uptime, recording count, and system health
- **Configuration Panel**: Real-time settings adjustment
- **Media Gallery**: Browse recordings and screenshots with thumbnails

### Mobile Support

The interface is fully responsive and optimized for mobile devices:
- Touch-friendly controls
- Optimized video streaming
- Mobile-specific UI adjustments

## 🔌 API Endpoints

The system provides a REST API for integration with other applications.

### Core Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Web interface |
| `/video_feed` | GET | Live video stream |
| `/status` | GET | System status |
| `/config` | GET/POST | Configuration management |
| `/recordings` | GET | List recordings |
| `/screenshots` | GET | List screenshots |

### Status API Response

```json
{
    "motion_detected": false,
    "motion_status": "No Motion",
    "recording": false,
    "uptime": "2h 15m 30s",
    "system_uptime": "5d 12h 30m",
    "config": { ... }
}
```

### Configuration API

```bash
# Get current configuration
curl http://localhost:5000/config

# Update configuration
curl -X POST http://localhost:5000/config \
  -H "Content-Type: application/json" \
  -d '{"sensitivity": 0.5, "recording_duration": 15}'
```

## 📁 File Structure

```
raspberry-pi-security-camera/
├── security_camera.py          # Main application
├── config.json                 # Configuration file
├── requirements.txt            # Python dependencies
├── README.md                   # This file
├── templates/
│   └── index.html             # Web interface template
├── recordings/                # Video recordings directory
├── thumbnails/                # Video thumbnails directory
└── screenshots/               # Screenshot captures directory
```

## 🔧 Troubleshooting

### Common Issues

#### Camera Not Detected
```bash
# Check camera devices
ls /dev/video*

# Test camera with OpenCV
python -c "import cv2; cap = cv2.VideoCapture(0); print('Camera working:', cap.isOpened())"
```

#### Permission Errors
```bash
# Add user to video group
sudo usermod -a -G video $USER
# Logout and login again
```

#### High CPU Usage
- Reduce resolution: `"resolution": [320, 240]`
- Lower FPS: `"fps": 10`
- Increase motion threshold: `"motion_threshold": 8000`

#### Email Not Working
- Verify SMTP credentials
- Check firewall settings
- Use app passwords for Gmail
- Test SMTP connection manually

### Performance Optimization

<details>
<summary>Click to expand performance tips</summary>

#### Raspberry Pi 4 Optimization
```bash
# Increase GPU memory split
sudo raspi-config
# Advanced Options > Memory Split > 128

# Enable hardware acceleration
sudo nano /boot/config.txt
# Add: gpu_mem=128
```

#### Camera Settings
```json
{
    "resolution": [640, 480],  // Lower for better performance
    "fps": 15,                 // Reduce for lower CPU usage
    "motion_threshold": 7000   // Higher = less sensitive
}
```

#### System Monitoring
```bash
# Monitor system resources
htop
# Check camera processes
ps aux | grep security_camera
```

</details>

## 🚀 Performance Tips

### For Raspberry Pi 4
- **GPU Memory**: Set to 128MB in `raspi-config`
- **Resolution**: Use 640x480 for optimal performance
- **FPS**: 15 FPS provides good balance of quality and performance
- **Storage**: Use fast SD card (Class 10 or better)

### For Better Motion Detection
- **Lighting**: Ensure adequate lighting for better detection
- **Camera Position**: Mount camera at optimal height and angle
- **Sensitivity**: Adjust based on environment (indoor vs outdoor)

### Storage Management
- **Automatic Cleanup**: Implement log rotation and old file deletion
- **Compression**: Consider video compression for long-term storage
- **External Storage**: Use USB drive for additional storage

## 🤝 Contributing

We welcome contributions! Please see our contributing guidelines:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Commit your changes**: `git commit -m 'Add amazing feature'`
4. **Push to the branch**: `git push origin feature/amazing-feature`
5. **Open a Pull Request**

### Development Setup

```bash
# Clone your fork
git clone https://github.com/yourusername/raspberry-pi-security-camera.git

# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest tests/

# Run linting
flake8 security_camera.py
```

### Areas for Contribution

- 🐛 **Bug Fixes**: Report and fix issues
- ✨ **New Features**: Add functionality like cloud storage, AI detection
- 📚 **Documentation**: Improve guides and examples
- 🎨 **UI/UX**: Enhance web interface design
- ⚡ **Performance**: Optimize for different hardware configurations

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.


---

<div align="center">

**⭐ Star this repository if you found it helpful!**

Made with ❤️ for the Raspberry Pi community

</div>
