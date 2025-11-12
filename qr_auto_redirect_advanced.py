import cv2
import numpy as np
import time
import os
import webbrowser
import re

print("🚀 QR CODE AUTO-REDIRECT SCANNER")
print("=" * 60)
print("✅ Scans QR codes and automatically opens URLs in browser")
print("=" * 60)

class QRAutoRedirect:
    def __init__(self):
        self.qr_detector = cv2.QRCodeDetector()
        self.detected_codes = set()
        self.last_redirect_time = 0
        self.redirect_delay = 3  # seconds between redirects for same URL
        print("✅ QR Code auto-redirect system initialized")
    
    def is_valid_url(self, text):
        """Check if the text is a valid URL"""
        # Common URL patterns
        url_patterns = [
            r'https?://[^\s]+',
            r'www\.[^\s]+',
            r'[a-zA-Z0-9-]+\.[a-zA-Z]{2,}[^\s]*'
        ]
        
        for pattern in url_patterns:
            if re.search(pattern, text):
                return True
        return False
    
    def open_url(self, url):
        """Open URL in default web browser"""
        try:
            # Ensure URL has proper protocol
            if not url.startswith(('http://', 'https://')):
                if url.startswith('www.'):
                    url = 'https://' + url
                else:
                    url = 'https://' + url
                    
            print(f"🌐 Opening URL: {url}")
            webbrowser.open(url, new=2)  # new=2 opens in new tab if possible
            return True
            
        except Exception as e:
            print(f"❌ Failed to open URL: {e}")
            return False
    
    def process_qr_content(self, qr_data):
        """Process QR code content and redirect if it's a URL"""
        current_time = time.time()
        
        # Skip if we recently processed this URL
        if qr_data in self.detected_codes:
            if current_time - self.last_redirect_time < self.redirect_delay:
                return False
        
        self.detected_codes.add(qr_data)
        self.last_redirect_time = current_time
        
        print(f"🔍 QR Code detected: {qr_data}")
        
        # Check if it's a URL and open it
        if self.is_valid_url(qr_data):
            print("✅ Valid URL detected - redirecting to browser...")
            return self.open_url(qr_data)
        else:
            print("📝 Text content (not a URL):")
            print(f"   {qr_data}")
            return False
    
    def detect_qr_codes(self, frame):
        """Detect QR codes using OpenCV's built-in detector"""
        try:
            data, bbox, _ = self.qr_detector.detectAndDecode(frame)
            
            if data and bbox is not None:
                bbox = bbox.astype(int)
                return [{
                    'data': data,
                    'type': 'QRCODE',
                    'bbox': bbox,
                    'points': [(point[0], point[1]) for point in bbox[0]]
                }]
        except Exception as e:
            print(f"QR detection error: {e}")
        
        return []
    
    def draw_detections(self, frame, detections, redirect_status=False):
        """Draw bounding boxes and status on frame"""
        for detection in detections:
            if detection['type'] == 'QRCODE':
                points = detection['points']
                
                # Choose color based on redirect status
                color = (0, 255, 0) if redirect_status else (0, 165, 255)  # Green or Orange
                
                # Draw QR code polygon
                for i in range(len(points)):
                    cv2.line(frame, points[i], points[(i + 1) % len(points)], color, 3)
                
                # Add status text
                status_text = "REDIRECTING..." if redirect_status else "SCANNED"
                data_preview = detection['data'][:20] + ('...' if len(detection['data']) > 20 else '')
                
                cv2.putText(frame, f"QR: {data_preview}", (points[0][0], points[0][1] - 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                cv2.putText(frame, status_text, (points[0][0], points[0][1] - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        
        return frame

def test_webcam():
    """Test if webcam is accessible"""
    print("📷 Testing webcam access...")
    for camera_id in [0, 1, 2]:
        cap = cv2.VideoCapture(camera_id)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print(f"✅ Webcam {camera_id} is working! Frame size: {frame.shape}")
                cap.release()
                return camera_id
            cap.release()
        print(f"❌ Camera {camera_id} not accessible")
    return None

def main():
    # Test webcam first
    camera_id = test_webcam()
    if camera_id is None:
        print("❌ No working webcam found!")
        print("💡 Solutions:")
        print("   - Check if webcam is connected")
        print("   - Close other apps using camera")
        print("   - Try running as Administrator")
        input("Press Enter to exit...")
        return
    
    # Initialize auto-redirect system
    redirect_system = QRAutoRedirect()
    
    # Open webcam
    cap = cv2.VideoCapture(camera_id)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    print(f"🎥 Starting QR auto-redirect on camera {camera_id}...")
    print("💡 Point camera at QR codes containing URLs")
    print("🌐 Valid URLs will automatically open in your browser")
    print("⌨️  Controls:")
    print("   Q - Quit scanner")
    print("   S - Save screenshot")
    print("   C - Clear detected codes history")
    print("-" * 60)
    
    prev_time = time.time()
    frame_count = 0
    redirect_status = False
    redirect_display_time = 0
    
    try:
        while True:
            ret, frame = cap.read()
            frame_count += 1
            
            if not ret:
                print("❌ Cannot read frame from webcam")
                break
            
            # Calculate FPS
            current_time = time.time()
            fps = 1 / (current_time - prev_time) if prev_time > 0 else 0
            prev_time = current_time
            
            # Detect QR codes
            qr_codes = redirect_system.detect_qr_codes(frame)
            
            # Process QR codes and redirect if they contain URLs
            redirect_occurred = False
            for qr in qr_codes:
                if redirect_system.process_qr_content(qr['data']):
                    redirect_occurred = True
                    redirect_display_time = current_time
            
            # Show redirect status for 2 seconds
            show_redirect = (current_time - redirect_display_time) < 2.0
            
            # Draw detections on frame
            display_frame = frame.copy()
            if qr_codes:
                display_frame = redirect_system.draw_detections(display_frame, qr_codes, show_redirect)
            
            # Add info overlay
            cv2.putText(display_frame, f"FPS: {fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(display_frame, f"QR Codes: {len(redirect_system.detected_codes)}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(display_frame, f"Frame: {frame_count}", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Add status message
            if show_redirect:
                cv2.putText(display_frame, "REDIRECTING TO BROWSER...", 
                           (frame.shape[1]//2 - 150, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            cv2.putText(display_frame, "Press 'q' to quit", 
                       (10, display_frame.shape[0] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # Show frame
            cv2.imshow('QR Auto-Redirect Scanner', display_frame)
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                timestamp = int(time.time())
                filename = f"qr_scan_{timestamp}.jpg"
                cv2.imwrite(filename, display_frame)
                print(f"💾 Screenshot saved: {filename}")
            elif key == ord('c'):
                redirect_system.detected_codes.clear()
                print("🗑️ Cleared detected codes history")
                    
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
    
    print("=" * 60)
    print(f"✅ Scan session completed!")
    print(f"📊 Frames processed: {frame_count}")
    print(f"📊 Unique QR codes detected: {len(redirect_system.detected_codes)}")
    print("=" * 60)

if __name__ == "__main__":
    main()