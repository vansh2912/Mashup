#!/usr/bin/env python3
"""
Mashup Web Service - Roll Number: 102303641
A Flask-based web application that creates mashups and sends them via email.
"""

import os
import sys
import shutil
import zipfile
import smtplib
import re
import threading
from pathlib import Path
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from datetime import datetime

from flask import Flask, render_template, request, jsonify, flash, redirect, url_for


app = Flask(__name__)
app.secret_key = 'mashup-secret-key-102303641'

# Email configuration - UPDATE THESE WITH YOUR CREDENTIALS
EMAIL_CONFIG = {
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587,
    'sender_email': 'your-email@gmail.com',  # UPDATE THIS
    'sender_password': 'your-app-password',   # UPDATE THIS (Use App Password for Gmail)
}


def validate_email(email):
    """Validate email format."""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def search_and_download_videos(singer_name, num_videos, download_dir):
    """Search for singer's videos on YouTube and download them."""
    try:
        from youtubesearchpython import VideosSearch
        import yt_dlp
    except ImportError as e:
        raise Exception(f"Required package not installed: {e}")
    
    print(f"🔍 Searching for '{singer_name}' videos on YouTube...")
    
    videos_search = VideosSearch(f"{singer_name} songs", limit=num_videos + 5)
    results = videos_search.result()
    
    if not results or 'result' not in results or len(results['result']) == 0:
        raise Exception(f"No videos found for '{singer_name}'")
    
    video_urls = []
    for video in results['result'][:num_videos]:
        video_urls.append({
            'url': video['link'],
            'title': video['title']
        })
    
    print(f"✅ Found {len(video_urls)} videos")
    
    downloaded_files = []
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
        'quiet': True,
        'no_warnings': True,
        'extract_audio': True,
    }
    
    for i, video in enumerate(video_urls, 1):
        try:
            print(f"  [{i}/{len(video_urls)}] Downloading: {video['title'][:50]}...")
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(video['url'], download=True)
                filename = ydl.prepare_filename(info)
                downloaded_files.append(filename)
                
        except Exception as e:
            print(f"  ⚠️ Failed to download: {str(e)[:50]}")
            continue
    
    return downloaded_files


def convert_videos_to_audio(video_files, audio_dir):
    """Convert downloaded videos to audio files."""
    try:
        from moviepy.editor import VideoFileClip, AudioFileClip
    except ImportError:
        try:
            from moviepy import VideoFileClip, AudioFileClip
        except ImportError:
            raise Exception("moviepy not installed!")
    
    audio_files = []
    
    for i, video_path in enumerate(video_files, 1):
        try:
            if not os.path.exists(video_path):
                continue
            
            base_name = Path(video_path).stem
            safe_name = "".join(c for c in base_name if c.isalnum() or c in (' ', '-', '_'))[:50]
            audio_path = os.path.join(audio_dir, f"{safe_name}_{i}.mp3")
            
            try:
                clip = VideoFileClip(video_path)
                audio = clip.audio
                if audio is not None:
                    audio.write_audiofile(audio_path, verbose=False, logger=None)
                    audio.close()
                clip.close()
            except:
                try:
                    audio = AudioFileClip(video_path)
                    audio.write_audiofile(audio_path, verbose=False, logger=None)
                    audio.close()
                except:
                    continue
            
            audio_files.append(audio_path)
            
        except Exception:
            continue
    
    return audio_files


def cut_audio_files(audio_files, duration_seconds, cut_dir):
    """Cut first Y seconds from each audio file."""
    try:
        from pydub import AudioSegment
    except ImportError:
        raise Exception("pydub not installed!")
    
    cut_files = []
    duration_ms = duration_seconds * 1000
    
    for i, audio_path in enumerate(audio_files, 1):
        try:
            if not os.path.exists(audio_path):
                continue
            
            cut_path = os.path.join(cut_dir, f"cut_{i}.mp3")
            audio = AudioSegment.from_file(audio_path)
            
            if len(audio) < duration_ms:
                cut_audio = audio
            else:
                cut_audio = audio[:duration_ms]
            
            cut_audio.export(cut_path, format="mp3")
            cut_files.append(cut_path)
            
        except Exception:
            continue
    
    return cut_files


def merge_audio_files(audio_files, output_file):
    """Merge all audio clips into a single output file."""
    try:
        from pydub import AudioSegment
    except ImportError:
        raise Exception("pydub not installed!")
    
    if len(audio_files) == 0:
        raise Exception("No audio files to merge!")
    
    combined = AudioSegment.from_file(audio_files[0])
    
    for audio_path in audio_files[1:]:
        try:
            audio = AudioSegment.from_file(audio_path)
            combined += audio
        except Exception:
            continue
    
    combined.export(output_file, format="mp3")
    return output_file


def create_zip_file(mashup_file, zip_path):
    """Create a zip file containing the mashup."""
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.write(mashup_file, os.path.basename(mashup_file))
    return zip_path


def send_email_with_attachment(recipient_email, zip_file_path, singer_name):
    """Send email with the mashup zip file attached."""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['sender_email']
        msg['To'] = recipient_email
        msg['Subject'] = f'Your Mashup is Ready - {singer_name}'
        
        body = f"""
Hello!

Your mashup for "{singer_name}" has been created successfully!

Please find the attached zip file containing your mashup audio file.

Thank you for using our Mashup Service!

Best regards,
Mashup Web Service
Roll Number: 102303641
        """
        
        msg.attach(MIMEText(body, 'plain'))
        
        # Attach the zip file
        with open(zip_file_path, 'rb') as attachment:
            part = MIMEBase('application', 'octet-stream')
            part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {os.path.basename(zip_file_path)}'
            )
            msg.attach(part)
        
        # Send email
        with smtplib.SMTP(EMAIL_CONFIG['smtp_server'], EMAIL_CONFIG['smtp_port']) as server:
            server.starttls()
            server.login(EMAIL_CONFIG['sender_email'], EMAIL_CONFIG['sender_password'])
            server.send_message(msg)
        
        return True
        
    except Exception as e:
        print(f"Email error: {e}")
        return False


def process_mashup_request(singer_name, num_videos, duration, recipient_email):
    """Process the mashup request in the background."""
    work_dir = Path(f"mashup_temp_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    download_dir = work_dir / "downloads"
    audio_dir = work_dir / "audio"
    cut_dir = work_dir / "cut"
    output_dir = work_dir / "output"
    
    try:
        for directory in [download_dir, audio_dir, cut_dir, output_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"Processing mashup for: {singer_name}")
        print(f"{'='*60}")
        
        # Step 1: Download videos
        downloaded_files = search_and_download_videos(
            singer_name, num_videos, str(download_dir)
        )
        
        if not downloaded_files:
            raise Exception("Failed to download any videos")
        
        # Step 2: Convert to audio
        audio_files = convert_videos_to_audio(downloaded_files, str(audio_dir))
        
        if not audio_files:
            raise Exception("Failed to convert videos to audio")
        
        # Step 3: Cut audio clips
        cut_files = cut_audio_files(audio_files, duration, str(cut_dir))
        
        if not cut_files:
            raise Exception("Failed to cut audio files")
        
        # Step 4: Merge
        output_file = str(output_dir / f"mashup_{singer_name.replace(' ', '_')}.mp3")
        merge_audio_files(cut_files, output_file)
        
        # Step 5: Create zip
        zip_path = str(output_dir / f"mashup_{singer_name.replace(' ', '_')}.zip")
        create_zip_file(output_file, zip_path)
        
        # Step 6: Send email
        email_sent = send_email_with_attachment(recipient_email, zip_path, singer_name)
        
        if email_sent:
            print(f"✅ Mashup sent to {recipient_email}")
        else:
            print(f"⚠️ Failed to send email to {recipient_email}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        
    finally:
        # Cleanup
        if work_dir.exists():
            try:
                shutil.rmtree(work_dir)
            except:
                pass


@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')


@app.route('/create-mashup', methods=['POST'])
def create_mashup():
    """Handle mashup creation request."""
    try:
        # Get form data
        singer_name = request.form.get('singer_name', '').strip()
        num_videos = request.form.get('num_videos', '').strip()
        duration = request.form.get('duration', '').strip()
        email = request.form.get('email', '').strip()
        
        # Validate inputs
        errors = []
        
        if not singer_name:
            errors.append("Singer name is required")
        
        try:
            num_videos = int(num_videos)
            if num_videos <= 10:
                errors.append("Number of videos must be greater than 10")
        except (ValueError, TypeError):
            errors.append("Number of videos must be a valid number")
        
        try:
            duration = int(duration)
            if duration <= 20:
                errors.append("Duration must be greater than 20 seconds")
        except (ValueError, TypeError):
            errors.append("Duration must be a valid number")
        
        if not email:
            errors.append("Email is required")
        elif not validate_email(email):
            errors.append("Please enter a valid email address")
        
        if errors:
            return jsonify({'success': False, 'errors': errors}), 400
        
        # Start processing in background
        thread = threading.Thread(
            target=process_mashup_request,
            args=(singer_name, num_videos, duration, email)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'success': True,
            'message': f'Your mashup is being created! You will receive it at {email} shortly.'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'errors': [str(e)]}), 500


if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    
    print("=" * 60)
    print("🎵 MASHUP WEB SERVICE - Roll Number: 102303641")
    print("=" * 60)
    print("\n⚠️  IMPORTANT: Update EMAIL_CONFIG in app.py with your credentials!")
    print("    - Use Gmail with an App Password (not your regular password)")
    print("    - Enable 2-Factor Authentication in Gmail first")
    print("    - Generate App Password: Google Account > Security > App Passwords\n")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
