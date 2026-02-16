import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import cv2
from ultralytics import YOLO
import cvzone
import os
from datetime import datetime
import smtplib, ssl, threading
from email.message import EmailMessage
from email.utils import formatdate
from PIL import Image, ImageTk
import json

class SurveillanceApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Professional Surveillance Detection System")
        self.root.geometry("1400x900")
        self.root.configure(bg='#2c3e50')
        
        # Variables
        self.is_running = False
        self.cap = None
        self.model = None
        self.video_source = None
        self.frame_count = 0
        # Current active classes (no counting, just status)
        self.active_classes = {
            'weapon': False,
            'running': False, 
            'fighting': False,
            'falldown': False,
            'normal': False
        }
        self.last_sent_time = {"weapon": None, "fighting": None}
        
        # Settings
        self.settings = {
            'email_sender': '',
            'email_password': '',
            'default_receiver': '',
            'confidence_threshold': 0.7,
            'cooldown_seconds': 10,
            'model_path': 'best.pt'
        }
        
        self.load_settings()
        self.setup_ui()
        
    def setup_ui(self):
        # Main container
        main_frame = tk.Frame(self.root, bg='#2c3e50')
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(main_frame, text="🔒 Surveillance Detection System", 
                              font=('Arial', 24, 'bold'), fg='#ecf0f1', bg='#2c3e50')
        title_label.pack(pady=(0, 20))
        
        # Top control panel
        control_frame = tk.Frame(main_frame, bg='#34495e', relief='raised', bd=2)
        control_frame.pack(fill='x', pady=(0, 10))
        
        # Control buttons
        btn_frame = tk.Frame(control_frame, bg='#34495e')
        btn_frame.pack(side='left', padx=20, pady=15)
        
        self.start_btn = tk.Button(btn_frame, text="▶ Start Detection", 
                                  command=self.start_detection,
                                  bg='#27ae60', fg='white', font=('Arial', 12, 'bold'),
                                  padx=20, pady=8, relief='flat')
        self.start_btn.pack(side='left', padx=(0, 10))
        
        self.stop_btn = tk.Button(btn_frame, text="⏹ Stop Detection", 
                                 command=self.stop_detection,
                                 bg='#e74c3c', fg='white', font=('Arial', 12, 'bold'),
                                 padx=20, pady=8, relief='flat', state='disabled')
        self.stop_btn.pack(side='left', padx=(0, 10))
        
        self.load_video_btn = tk.Button(btn_frame, text="📁 Load Video", 
                                       command=self.load_video_file,
                                       bg='#3498db', fg='white', font=('Arial', 12, 'bold'),
                                       padx=20, pady=8, relief='flat')
        self.load_video_btn.pack(side='left', padx=(0, 10))
        
        self.camera_btn = tk.Button(btn_frame, text="📷 Use Camera", 
                                   command=self.use_camera,
                                   bg='#9b59b6', fg='white', font=('Arial', 12, 'bold'),
                                   padx=20, pady=8, relief='flat')
        self.camera_btn.pack(side='left', padx=(0, 10))
        
        # Status and Activity Indicator frame
        status_main_frame = tk.Frame(control_frame, bg='#34495e')
        status_main_frame.pack(side='right', padx=20, pady=15)
        
        # System Status
        status_frame = tk.Frame(status_main_frame, bg='#34495e')
        status_frame.pack(side='top', anchor='e')
        
        tk.Label(status_frame, text="Status:", font=('Arial', 12, 'bold'), 
                fg='#ecf0f1', bg='#34495e').pack(side='left')
        
        self.status_label = tk.Label(status_frame, text="Ready", 
                                    font=('Arial', 12), fg='#f39c12', bg='#34495e')
        self.status_label.pack(side='left', padx=(10, 0))
        
        # Activity Indicator - Beautiful current status display
        activity_frame = tk.Frame(status_main_frame, bg='#34495e')
        activity_frame.pack(side='top', anchor='e', pady=(5, 0))
        
        # Current Activity Status Header
        header_frame = tk.Frame(activity_frame, bg='#34495e')
        header_frame.pack(side='top', anchor='e')
        
        tk.Label(header_frame, text="🔍 Current Activity Status", 
                font=('Arial', 10, 'bold'), fg='#ecf0f1', bg='#34495e').pack()
        
        # Activity indicators - Row 1
        activity_row1 = tk.Frame(activity_frame, bg='#34495e')
        activity_row1.pack(side='top', anchor='e', pady=(5, 0))
        
        # Weapon status
        self.weapon_status = tk.Label(activity_row1, text="🔫 WEAPON", 
                                     font=('Arial', 9, 'bold'), fg='#7f8c8d', bg='#34495e',
                                     relief='raised', bd=1, padx=8, pady=3)
        self.weapon_status.pack(side='left', padx=2)
        
        # Fighting status
        self.fighting_status = tk.Label(activity_row1, text="👊 FIGHTING", 
                                       font=('Arial', 9, 'bold'), fg='#7f8c8d', bg='#34495e',
                                       relief='raised', bd=1, padx=8, pady=3)
        self.fighting_status.pack(side='left', padx=2)
        
        # Running status
        self.running_status = tk.Label(activity_row1, text="🏃 RUNNING", 
                                      font=('Arial', 9, 'bold'), fg='#7f8c8d', bg='#34495e',
                                      relief='raised', bd=1, padx=8, pady=3)
        self.running_status.pack(side='left', padx=2)
        
        # Activity indicators - Row 2
        activity_row2 = tk.Frame(activity_frame, bg='#34495e')
        activity_row2.pack(side='top', anchor='e', pady=(3, 0))
        
        # Falldown status
        self.falldown_status = tk.Label(activity_row2, text="🤕 FALLDOWN", 
                                       font=('Arial', 9, 'bold'), fg='#7f8c8d', bg='#34495e',
                                       relief='raised', bd=1, padx=8, pady=3)
        self.falldown_status.pack(side='left', padx=2)
        
        # Normal status
        self.normal_status = tk.Label(activity_row2, text="✅ NORMAL", 
                                     font=('Arial', 9, 'bold'), fg='#7f8c8d', bg='#34495e',
                                     relief='raised', bd=1, padx=8, pady=3)
        self.normal_status.pack(side='left', padx=2)
        
        # Email status (special styling)
        self.email_status = tk.Label(activity_row2, text="📧 EMAIL READY", 
                                    font=('Arial', 9, 'bold'), fg='#3498db', bg='#2c3e50',
                                    relief='raised', bd=2, padx=10, pady=4)
        self.email_status.pack(side='left', padx=5)
        
        # System info row
        system_frame = tk.Frame(activity_frame, bg='#34495e')
        system_frame.pack(side='top', anchor='e', pady=(8, 0))
        
        # Processing indicator (pulsing)
        self.processing_indicator = tk.Label(system_frame, text="⚪ STANDBY", 
                                            font=('Arial', 9, 'bold'), fg='#95a5a6', bg='#34495e',
                                            relief='flat', padx=8, pady=2)
        self.processing_indicator.pack(side='left', padx=(0, 10))
        
        # Frame counter (elegant)
        self.frame_counter = tk.Label(system_frame, text="📊 Frames: 0", 
                                     font=('Arial', 9), fg='#bdc3c7', bg='#34495e')
        self.frame_counter.pack(side='left')
        
        # Main content area
        content_frame = tk.Frame(main_frame, bg='#2c3e50')
        content_frame.pack(fill='both', expand=True)
        
        # Left panel - Video display
        video_frame = tk.LabelFrame(content_frame, text="📹 Live Feed", 
                                   font=('Arial', 14, 'bold'), fg='#ecf0f1', 
                                   bg='#34495e', relief='raised', bd=2)
        video_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        self.video_label = tk.Label(video_frame, bg='black', 
                                   text="No video source selected\nClick 'Load Video' or 'Use Camera'",
                                   fg='white', font=('Arial', 14))
        self.video_label.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Right panel
        right_panel = tk.Frame(content_frame, bg='#2c3e50')
        right_panel.pack(side='right', fill='y', padx=(10, 0))
        
        # Settings panel
        settings_frame = tk.LabelFrame(right_panel, text="⚙️ Settings", 
                                      font=('Arial', 12, 'bold'), fg='#ecf0f1', 
                                      bg='#34495e', width=350, relief='raised', bd=2)
        settings_frame.pack(fill='x', pady=(0, 10))
        settings_frame.pack_propagate(False)
        
        # Confidence threshold
        tk.Label(settings_frame, text="Confidence Threshold:", 
                font=('Arial', 10), fg='#ecf0f1', bg='#34495e').grid(row=0, column=0, sticky='w', padx=10, pady=5)
        
        self.confidence_var = tk.DoubleVar(value=self.settings['confidence_threshold'])
        confidence_scale = tk.Scale(settings_frame, from_=0.1, to=1.0, resolution=0.1,
                                   orient='horizontal', variable=self.confidence_var,
                                   bg='#34495e', fg='#ecf0f1', highlightbackground='#34495e')
        confidence_scale.grid(row=0, column=1, sticky='ew', padx=(10, 10), pady=5)
        
        # Cooldown seconds
        tk.Label(settings_frame, text="Alert Cooldown (sec):", 
                font=('Arial', 10), fg='#ecf0f1', bg='#34495e').grid(row=1, column=0, sticky='w', padx=10, pady=5)
        
        self.cooldown_var = tk.IntVar(value=self.settings['cooldown_seconds'])
        cooldown_spin = tk.Spinbox(settings_frame, from_=5, to=60, textvariable=self.cooldown_var,
                                  width=10, bg='#ecf0f1', font=('Arial', 10))
        cooldown_spin.grid(row=1, column=1, sticky='w', padx=10, pady=5)
        
        # Email settings
        tk.Label(settings_frame, text="Receiver Email:", 
                font=('Arial', 10), fg='#ecf0f1', bg='#34495e').grid(row=2, column=0, sticky='w', padx=10, pady=5)
        
        self.email_var = tk.StringVar(value=self.settings['default_receiver'])
        email_entry = tk.Entry(settings_frame, textvariable=self.email_var, width=25,
                              bg='#ecf0f1', font=('Arial', 10))
        email_entry.grid(row=2, column=1, sticky='ew', padx=10, pady=5)
        
        # Save settings button
        save_btn = tk.Button(settings_frame, text="💾 Save Settings", 
                            command=self.save_settings,
                            bg='#16a085', fg='white', font=('Arial', 10, 'bold'),
                            relief='flat', pady=5)
        save_btn.grid(row=3, column=0, columnspan=2, sticky='ew', padx=10, pady=10)
        
        settings_frame.grid_columnconfigure(1, weight=1)
        
        # Detection log
        log_frame = tk.LabelFrame(right_panel, text="📊 Detection Log", 
                                 font=('Arial', 12, 'bold'), fg='#ecf0f1', 
                                 bg='#34495e', relief='raised', bd=2)
        log_frame.pack(fill='both', expand=True)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=20, width=45,
                                                 bg='#2c3e50', fg='#ecf0f1',
                                                 font=('Consolas', 9),
                                                 insertbackground='white')
        self.log_text.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Clear log button
        clear_btn = tk.Button(log_frame, text="🗑️ Clear Log", 
                             command=self.clear_log,
                             bg='#e67e22', fg='white', font=('Arial', 10, 'bold'),
                             relief='flat', pady=5)
        clear_btn.pack(side='bottom', fill='x', padx=10, pady=(0, 10))
        
    def update_processing_indicator(self, active=True):
        """Update processing activity indicator with beautiful pulsing effect"""
        if active:
            self.processing_indicator.config(text="🟢 ACTIVE", fg='#27ae60', 
                                           relief='raised', bd=1)
            self.root.after(500, lambda: self.processing_indicator.config(text="🔴 ACTIVE", fg='#e74c3c') if self.is_running else None)
            self.root.after(1000, lambda: self.processing_indicator.config(text="🟢 ACTIVE", fg='#27ae60') if self.is_running else None)
        else:
            self.processing_indicator.config(text="⚪ STANDBY", fg='#95a5a6',
                                           relief='flat', bd=0)
    
    def update_email_indicator(self, status="ready"):
        """Update email status with beautiful styling"""
        if status == "sending":
            self.email_status.config(text="📧 SENDING...", fg='#f39c12', bg='#e67e22',
                                   relief='raised', bd=2)
        elif status == "success":
            self.email_status.config(text="📧 SENT ✓", fg='#ffffff', bg='#27ae60',
                                   relief='raised', bd=2)
            self.root.after(3000, lambda: self.email_status.config(text="📧 EMAIL READY", 
                                                                  fg='#3498db', bg='#2c3e50'))
        elif status == "error":
            self.email_status.config(text="📧 FAILED ✗", fg='#ffffff', bg='#e74c3c',
                                   relief='raised', bd=2)
            self.root.after(3000, lambda: self.email_status.config(text="📧 EMAIL READY", 
                                                                  fg='#3498db', bg='#2c3e50'))
        else:  # ready
            self.email_status.config(text="📧 EMAIL READY", fg='#3498db', bg='#2c3e50',
                                   relief='raised', bd=2)
    
    def update_activity_status(self):
        """Update beautiful activity status indicators"""
        
        # Reset all to inactive state first
        inactive_style = {'fg': '#7f8c8d', 'bg': '#34495e', 'relief': 'flat', 'bd': 1}
        
        # Weapon status
        if self.active_classes['weapon']:
            self.weapon_status.config(text="🔫 WEAPON DETECTED!", fg='#ffffff', bg='#e74c3c',
                                    relief='raised', bd=3, font=('Arial', 9, 'bold'))
        else:
            self.weapon_status.config(text="🔫 WEAPON", **inactive_style,
                                    font=('Arial', 9, 'bold'))
        
        # Fighting status
        if self.active_classes['fighting']:
            self.fighting_status.config(text="👊 FIGHTING ALERT!", fg='#ffffff', bg='#e67e22',
                                      relief='raised', bd=3, font=('Arial', 9, 'bold'))
        else:
            self.fighting_status.config(text="👊 FIGHTING", **inactive_style,
                                      font=('Arial', 9, 'bold'))
        
        # Running status
        if self.active_classes['running']:
            self.running_status.config(text="🏃 RUNNING DETECTED", fg='#2c3e50', bg='#f39c12',
                                     relief='raised', bd=3, font=('Arial', 9, 'bold'))
        else:
            self.running_status.config(text="🏃 RUNNING", **inactive_style,
                                     font=('Arial', 9, 'bold'))
        
        # Falldown status
        if self.active_classes['falldown']:
            self.falldown_status.config(text="🤕 PERSON DOWN!", fg='#ffffff', bg='#9b59b6',
                                      relief='raised', bd=3, font=('Arial', 9, 'bold'))
        else:
            self.falldown_status.config(text="🤕 FALLDOWN", **inactive_style,
                                      font=('Arial', 9, 'bold'))
        
        # Normal status
        if self.active_classes['normal']:
            self.normal_status.config(text="✅ NORMAL ACTIVITY", fg='#ffffff', bg='#27ae60',
                                    relief='raised', bd=2, font=('Arial', 9, 'bold'))
        else:
            self.normal_status.config(text="✅ NORMAL", **inactive_style,
                                    font=('Arial', 9, 'bold'))
    
    def update_counters(self):
        """Update frame counter with elegant styling"""
        self.frame_counter.config(text=f"📊 Frames: {self.frame_count:,}")
        self.update_activity_status()
    
    
        self.log_message("System initialized and ready", "INFO")
    
    def format_class_list(self):
        """Format available detection classes for email"""
        if self.model and hasattr(self.model, 'names'):
            class_list = []
            for class_id, class_name in self.model.names.items():
                class_list.append(f"   • {class_name} (ID: {class_id})")
            return "\n".join(class_list)
        return "   • Classes will be loaded when detection starts"
        
    def load_settings(self):
        """Load settings from JSON file"""
        try:
            if os.path.exists('surveillance_settings.json'):
                with open('surveillance_settings.json', 'r') as f:
                    saved_settings = json.load(f)
                    self.settings.update(saved_settings)
        except Exception as e:
            print(f"Failed to load settings: {e}")
    
    def save_settings(self):
        """Save current settings to JSON file"""
        try:
            self.settings['confidence_threshold'] = self.confidence_var.get()
            self.settings['cooldown_seconds'] = self.cooldown_var.get()
            self.settings['default_receiver'] = self.email_var.get()
            
            with open('surveillance_settings.json', 'w') as f:
                json.dump(self.settings, f, indent=4)
            
            messagebox.showinfo("Settings", "Settings saved successfully!")
            self.log_message("Settings saved successfully", "INFO")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save settings: {e}")
            self.log_message(f"Failed to save settings: {e}", "ERROR")
    
    def load_video_file(self):
        """Load video file"""
        file_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")]
        )
        if file_path:
            self.video_source = file_path
            self.log_message(f"Video file loaded: {os.path.basename(file_path)}", "INFO")
            messagebox.showinfo("Video Loaded", f"Video loaded: {os.path.basename(file_path)}")
    
    def use_camera(self):
        """Use camera as video source"""
        self.video_source = 0
        self.log_message("Camera selected as video source", "INFO")
        messagebox.showinfo("Camera", "Camera selected as video source")
    
    def start_detection(self):
        """Start the detection process"""
        if not self.video_source:
            messagebox.showerror("Error", "Please select a video source first!")
            return
        
        try:
            # Load YOLO model
            if not os.path.exists(self.settings['model_path']):
                messagebox.showerror("Error", f"Model file not found: {self.settings['model_path']}")
                return
            
            self.model = YOLO(self.settings['model_path'])
            self.cap = cv2.VideoCapture(self.video_source)
            
            if not self.cap.isOpened():
                messagebox.showerror("Error", "Failed to open video source!")
                return
            
            self.is_running = True
            self.start_btn.configure(state='disabled')
            self.stop_btn.configure(state='normal')
            self.status_label.configure(text="Running", fg='#27ae60')
            
            self.log_message("Detection started", "INFO")
            self.process_video()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start detection: {e}")
            self.log_message(f"Failed to start detection: {e}", "ERROR")
    
    def stop_detection(self):
        """Stop the detection process"""
        self.is_running = False
        if self.cap:
            self.cap.release()
        
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')
        self.status_label.configure(text="Stopped", fg='#e74c3c')
        
        # Reset indicators
        self.update_processing_indicator(False)
        self.update_email_indicator("ready")
        # Reset all activity status
        for key in self.active_classes:
            self.active_classes[key] = False
        self.update_activity_status()
        
        self.video_label.configure(image='', text="Detection stopped")
        self.log_message("Detection stopped", "INFO")
    
    def process_video(self):
        """Process video frames"""
        if not self.is_running:
            return
        
        ret, frame = self.cap.read()
        if not ret:
            self.log_message("End of video reached or camera disconnected", "INFO")
            self.stop_detection()
            return
        
        self.frame_count += 1
        if self.frame_count % 3 != 0:  # Skip 2 frames, process every 3rd frame
            self.root.after(30, self.process_video)
            return
        
        # Update counters
        self.update_counters()
        
        # Show processing activity
        if self.frame_count % 6 == 0:  # Blink every 2 processed frames
            self.update_processing_indicator(True)
        
        # Fixed video size - same as original code
        frame = cv2.resize(frame, (1020, 600))
        
        # Log frame processing occasionally
        if self.frame_count % 150 == 0:  # Every ~5 seconds at 30fps
            self.log_message(f"Processing frame {self.frame_count}", "INFO")
        
        # Run detection
        results = self.model.track(frame, persist=True, verbose=False)
        
        detection_count = 0
        # Reset current frame activity status
        for key in self.active_classes:
            self.active_classes[key] = False
            
        if results[0].boxes is not None and results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy().astype(int)
            class_ids = results[0].boxes.cls.int().cpu().tolist()
            confs = results[0].boxes.conf.cpu().numpy()
            names = self.model.names
            
            for box, class_id, conf in zip(boxes, class_ids, confs):
                if conf < self.settings['confidence_threshold']:
                    continue
                
                detection_count += 1
                x1, y1, x2, y2 = box
                cls_name = names[class_id]
                
                # Update activity status (no counting, just current state)
                cls_lower = cls_name.lower()
                if cls_lower in self.active_classes:
                    self.active_classes[cls_lower] = True
                elif cls_lower in ['person', 'people']:  # Map person/people to normal
                    self.active_classes['normal'] = True
                
                # Draw detection
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cvzone.putTextRect(frame, f'{cls_name} {conf:.2f}', (x1, y1), scale=1, thickness=1)
                
                # Log all detections (not just alerts)
                self.log_message(f"Detection: {cls_name} (confidence: {conf:.2%})", "INFO")
                
                # Check for alerts and pass class_id
                if cls_name.lower() in ["weapon", "fighting"]:
                    self.handle_detection(frame, cls_name, conf, class_id)
        
        # Log detection summary occasionally  
        if detection_count > 0 and self.frame_count % 30 == 0:
            active_activities = [cls for cls, active in self.active_classes.items() if active]
            self.log_message(f"Frame {self.frame_count}: Active → {', '.join(active_activities) if active_activities else 'None'}", "INFO")
        
        # Display frame
        self.display_frame(frame)
        
        # Schedule next frame
        self.root.after(30, self.process_video)
    
    def handle_detection(self, frame, cls_name, confidence, class_id):
        """Handle weapon/fighting detection with detailed class information"""
        now = datetime.now()
        last_time = self.last_sent_time.get(cls_name.lower())
        
        if not last_time or (now - last_time).seconds > self.settings['cooldown_seconds']:
            # Save frame
            os.makedirs("alerts", exist_ok=True)
            image_name = f"alerts/alert_{cls_name}_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(image_name, frame)
            
            # Prepare class information
            class_info = {
                'class_name': cls_name,
                'class_id': class_id,
                'confidence': confidence
            }
            
            # Log detection with detailed info
            detection_msg = f"🚨 CRITICAL ALERT: {cls_name.upper()} DETECTED!\n   → Class ID: {class_id}\n   → Confidence: {confidence:.2%}\n   → Image saved: {os.path.basename(image_name)}"
            self.log_message(detection_msg, "ALERT")
            
            # Send email in background with detailed class info
            threading.Thread(target=self.send_email_alert, 
                           args=(image_name, cls_name, class_info), daemon=True).start()
            
            self.last_sent_time[cls_name.lower()] = now
    
    def send_email_alert(self, image_path, detected_class, class_info):
        """Send email alert with detailed class information"""
        try:
            # Update email indicator to sending
            self.update_email_indicator("sending")
            
            # Log email sending start
            self.log_message(f"📤 Sending email alert for: {detected_class.upper()}", "EMAIL")
            
            subject_text = f'🚨 SECURITY ALERT: {detected_class.upper()} Detected!'
            body_text = f"""🚨 SECURITY ALERT - Surveillance Detection System

⚠️  Alert Type: {detected_class.upper()}
🕐 Detection Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
🎯 Detected Activity: {class_info['class_name']}
📊 Confidence Level: {class_info['confidence']:.2%}

This is an automated security alert from the Professional Surveillance Detection System.
Please review the attached image for visual confirmation of the detected activity.

System Status: Active Monitoring
Alert Cooldown: {self.settings['cooldown_seconds']} seconds

⚠️  IMMEDIATE ATTENTION REQUIRED ⚠️
"""
            
            msg = EmailMessage()
            msg['Subject'] = subject_text
            msg['From'] = self.settings['email_sender']
            msg['To'] = self.settings['default_receiver']
            msg['Date'] = formatdate(localtime=True)
            msg.set_content(body_text)
            
            # Log attachment process
            self.log_message(f"📎 Attaching image: {os.path.basename(image_path)}", "EMAIL")
            
            with open(image_path, 'rb') as f:
                img_data = f.read()
                filename = f'ALERT_{detected_class}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.jpg'
                msg.add_attachment(img_data, maintype='image', subtype='jpeg', filename=filename)
            
            # Log SMTP connection
            self.log_message(f"🔗 Connecting to SMTP server...", "EMAIL")
            
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as smtp:
                smtp.login(self.settings['email_sender'], self.settings['email_password'])
                smtp.send_message(msg)
            
            # Success notification
            success_msg = f"✅ EMAIL SENT SUCCESSFULLY!\n   → Alert: {detected_class.upper()}\n   → Confidence: {class_info['confidence']:.2%}\n   → Recipient: {self.settings['default_receiver']}"
            self.log_message(success_msg, "EMAIL")
            
            # Update email indicator to success
            self.update_email_indicator("success")
            
            # Show desktop notification if available
            try:
                import plyer
                plyer.notification.notify(
                    title=f"🚨 {detected_class.upper()} Alert Sent",
                    message=f"Email notification sent successfully!\nConfidence: {class_info['confidence']:.2%}",
                    timeout=5
                )
            except:
                pass  # plyer not available, skip notification
            
        except Exception as e:
            error_msg = f"❌ EMAIL FAILED: {str(e)}\n   → Alert: {detected_class.upper()}\n   → Recipient: {self.settings['default_receiver']}"
            self.log_message(error_msg, "ERROR")
            # Update email indicator to error
            self.update_email_indicator("error")
    
    def display_frame(self, frame):
        """Display frame in tkinter label"""
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(frame_rgb)
        photo = ImageTk.PhotoImage(image)
        
        self.video_label.configure(image=photo, text="")
        self.video_label.image = photo
    
    def log_message(self, message, level="INFO"):
        """Add message to log"""
        try:
            timestamp = datetime.now().strftime('%H:%M:%S')
            
            # Color coding for different log levels
            colors = {
                "INFO": "#3498db",
                "ALERT": "#e74c3c", 
                "EMAIL": "#27ae60",
                "ERROR": "#e67e22"
            }
            
            log_entry = f"[{timestamp}] [{level}] {message}\n"
            
            # Insert text and scroll to end
            self.log_text.insert(tk.END, log_entry)
            self.log_text.see(tk.END)
            
            # Force GUI update
            self.root.update_idletasks()
            
            # Also print to console for debugging
            print(log_entry.strip())
            
            # Keep log size manageable
            try:
                line_count = int(float(self.log_text.index(tk.END)))
                if line_count > 1000:
                    self.log_text.delete(1.0, "100.0")
            except:
                pass
                
        except Exception as e:
            print(f"Logging error: {e}")
    
    def clear_log(self):
        """Clear the log"""
        self.log_text.delete(1.0, tk.END)
        self.log_message("Log cleared", "INFO")
    
    def on_closing(self):
        """Handle application closing"""
        if self.is_running:
            self.stop_detection()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SurveillanceApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()