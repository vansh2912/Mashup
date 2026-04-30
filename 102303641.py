#!/usr/bin/env python3
"""
Mashup Program - Roll Number: 102303641
Downloads YouTube videos of a singer, converts to audio, cuts to specified duration,
and merges all audio clips into a single mashup file.

Usage: python 102303641.py <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>
Example: python 102303641.py "Sharry Maan" 20 20 102303641-output.mp3
"""

import sys
import os
import shutil
from pathlib import Path


def validate_arguments(args):
    """Validate command line arguments."""
    if len(args) != 5:
        print("Error: Incorrect number of parameters!")
        print(f"Expected: 4 arguments, Got: {len(args) - 1}")
        print("\nUsage: python 102303641.py <SingerName> <NumberOfVideos> <AudioDuration> <OutputFileName>")
        print('Example: python 102303641.py "Sharry Maan" 20 20 102303641-output.mp3')
        return None
    
    singer_name = args[1]
    
    # Validate NumberOfVideos (must be > 10)
    try:
        num_videos = int(args[2])
        if num_videos <= 10:
            print("Error: Number of videos must be greater than 10!")
            return None
    except ValueError:
        print(f"Error: '{args[2]}' is not a valid number for NumberOfVideos!")
        return None
    
    # Validate AudioDuration (must be > 20)
    try:
        audio_duration = int(args[3])
        if audio_duration <= 20:
            print("Error: Audio duration must be greater than 20 seconds!")
            return None
    except ValueError:
        print(f"Error: '{args[3]}' is not a valid number for AudioDuration!")
        return None
    
    output_file = args[4]
    
    # Validate output file extension
    if not output_file.lower().endswith('.mp3'):
        print("Warning: Output file should have .mp3 extension. Adding it automatically.")
        output_file += '.mp3'
    
    return {
        'singer_name': singer_name,
        'num_videos': num_videos,
        'audio_duration': audio_duration,
        'output_file': output_file
    }


def search_and_download_videos(singer_name, num_videos, download_dir):
    """Search for singer's videos on YouTube and download them."""
    try:
        from youtubesearchpython import VideosSearch
        import yt_dlp
    except ImportError as e:
        print(f"Error: Required package not installed - {e}")
        print("Please install required packages:")
        print("  pip install youtube-search-python yt-dlp")
        sys.exit(1)
    
    print(f"\n🔍 Searching for '{singer_name}' videos on YouTube...")
    
    try:
        # Search for videos
        videos_search = VideosSearch(f"{singer_name} songs", limit=num_videos + 5)
        results = videos_search.result()
        
        if not results or 'result' not in results or len(results['result']) == 0:
            print(f"Error: No videos found for '{singer_name}'")
            return []
        
        video_urls = []
        for video in results['result'][:num_videos]:
            video_urls.append({
                'url': video['link'],
                'title': video['title']
            })
        
        print(f"✅ Found {len(video_urls)} videos")
        
        # Download videos
        print(f"\n📥 Downloading {len(video_urls)} videos...")
        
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
                print(f"  ⚠️ Failed to download '{video['title'][:30]}...': {str(e)[:50]}")
                continue
        
        print(f"✅ Successfully downloaded {len(downloaded_files)} videos")
        return downloaded_files
        
    except Exception as e:
        print(f"Error during search/download: {e}")
        return []


def convert_videos_to_audio(video_files, audio_dir):
    """Convert downloaded videos to audio files."""
    try:
        from moviepy.editor import VideoFileClip, AudioFileClip
    except ImportError:
        try:
            from moviepy import VideoFileClip, AudioFileClip
        except ImportError:
            print("Error: moviepy not installed!")
            print("Please install: pip install moviepy")
            sys.exit(1)
    
    print(f"\n🎵 Converting {len(video_files)} files to audio...")
    
    audio_files = []
    
    for i, video_path in enumerate(video_files, 1):
        try:
            if not os.path.exists(video_path):
                print(f"  ⚠️ File not found: {video_path}")
                continue
            
            base_name = Path(video_path).stem
            # Clean filename for safety
            safe_name = "".join(c for c in base_name if c.isalnum() or c in (' ', '-', '_'))[:50]
            audio_path = os.path.join(audio_dir, f"{safe_name}_{i}.mp3")
            
            print(f"  [{i}/{len(video_files)}] Converting: {safe_name[:40]}...")
            
            # Try to load as video first, then as audio
            try:
                clip = VideoFileClip(video_path)
                audio = clip.audio
                if audio is not None:
                    audio.write_audiofile(audio_path, verbose=False, logger=None)
                    audio.close()
                clip.close()
            except:
                # If video loading fails, try loading directly as audio
                try:
                    audio = AudioFileClip(video_path)
                    audio.write_audiofile(audio_path, verbose=False, logger=None)
                    audio.close()
                except Exception as e:
                    print(f"  ⚠️ Could not convert {safe_name}: {e}")
                    continue
            
            audio_files.append(audio_path)
            
        except Exception as e:
            print(f"  ⚠️ Error converting file: {e}")
            continue
    
    print(f"✅ Successfully converted {len(audio_files)} files to audio")
    return audio_files


def cut_audio_files(audio_files, duration_seconds, cut_dir):
    """Cut first Y seconds from each audio file."""
    try:
        from pydub import AudioSegment
    except ImportError:
        print("Error: pydub not installed!")
        print("Please install: pip install pydub")
        sys.exit(1)
    
    print(f"\n✂️ Cutting first {duration_seconds} seconds from {len(audio_files)} audio files...")
    
    cut_files = []
    duration_ms = duration_seconds * 1000
    
    for i, audio_path in enumerate(audio_files, 1):
        try:
            if not os.path.exists(audio_path):
                print(f"  ⚠️ File not found: {audio_path}")
                continue
            
            base_name = Path(audio_path).stem
            cut_path = os.path.join(cut_dir, f"cut_{i}.mp3")
            
            print(f"  [{i}/{len(audio_files)}] Cutting: {base_name[:40]}...")
            
            audio = AudioSegment.from_file(audio_path)
            
            # Cut the first Y seconds (or entire clip if shorter)
            if len(audio) < duration_ms:
                print(f"    ⚠️ Audio shorter than {duration_seconds}s, using full clip ({len(audio)//1000}s)")
                cut_audio = audio
            else:
                cut_audio = audio[:duration_ms]
            
            cut_audio.export(cut_path, format="mp3")
            cut_files.append(cut_path)
            
        except Exception as e:
            print(f"  ⚠️ Error cutting file: {e}")
            continue
    
    print(f"✅ Successfully cut {len(cut_files)} audio files")
    return cut_files


def merge_audio_files(audio_files, output_file):
    """Merge all audio clips into a single output file."""
    try:
        from pydub import AudioSegment
    except ImportError:
        print("Error: pydub not installed!")
        print("Please install: pip install pydub")
        sys.exit(1)
    
    print(f"\n🎶 Merging {len(audio_files)} audio clips into final mashup...")
    
    if len(audio_files) == 0:
        print("Error: No audio files to merge!")
        return None
    
    try:
        # Start with the first audio file
        combined = AudioSegment.from_file(audio_files[0])
        print(f"  [1/{len(audio_files)}] Added: {Path(audio_files[0]).stem}")
        
        # Append remaining audio files
        for i, audio_path in enumerate(audio_files[1:], 2):
            try:
                audio = AudioSegment.from_file(audio_path)
                combined += audio
                print(f"  [{i}/{len(audio_files)}] Added: {Path(audio_path).stem}")
            except Exception as e:
                print(f"  ⚠️ Error adding file: {e}")
                continue
        
        # Export the combined audio
        combined.export(output_file, format="mp3")
        
        duration_seconds = len(combined) / 1000
        print(f"\n✅ Mashup created successfully!")
        print(f"   📁 Output file: {output_file}")
        print(f"   ⏱️ Total duration: {duration_seconds:.1f} seconds ({duration_seconds/60:.1f} minutes)")
        
        return output_file
        
    except Exception as e:
        print(f"Error during merge: {e}")
        return None


def create_mashup(singer_name, num_videos, audio_duration, output_file):
    """Main function to create the mashup."""
    
    # Create working directories
    work_dir = Path("mashup_temp")
    download_dir = work_dir / "downloads"
    audio_dir = work_dir / "audio"
    cut_dir = work_dir / "cut"
    
    # Clean up any existing temp directory
    if work_dir.exists():
        shutil.rmtree(work_dir)
    
    # Create directories
    for directory in [download_dir, audio_dir, cut_dir]:
        directory.mkdir(parents=True, exist_ok=True)
    
    try:
        print("=" * 60)
        print(f"🎵 MASHUP CREATOR - Roll Number: 102303641")
        print("=" * 60)
        print(f"Singer: {singer_name}")
        print(f"Number of videos: {num_videos}")
        print(f"Duration per clip: {audio_duration} seconds")
        print(f"Output file: {output_file}")
        print("=" * 60)
        
        # Step 1: Search and download videos
        downloaded_files = search_and_download_videos(
            singer_name, 
            num_videos, 
            str(download_dir)
        )
        
        if not downloaded_files:
            print("\n❌ Failed: No videos were downloaded!")
            return False
        
        # Step 2: Convert videos to audio
        audio_files = convert_videos_to_audio(
            downloaded_files, 
            str(audio_dir)
        )
        
        if not audio_files:
            print("\n❌ Failed: No audio files were created!")
            return False
        
        # Step 3: Cut first Y seconds from each audio
        cut_files = cut_audio_files(
            audio_files, 
            audio_duration, 
            str(cut_dir)
        )
        
        if not cut_files:
            print("\n❌ Failed: No audio files were cut!")
            return False
        
        # Step 4: Merge all audio clips
        result = merge_audio_files(cut_files, output_file)
        
        if result:
            print("\n" + "=" * 60)
            print("🎉 MASHUP CREATION COMPLETED SUCCESSFULLY!")
            print("=" * 60)
            return True
        else:
            print("\n❌ Failed: Could not create final mashup!")
            return False
            
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False
        
    finally:
        # Clean up temporary files
        print("\n🧹 Cleaning up temporary files...")
        if work_dir.exists():
            try:
                shutil.rmtree(work_dir)
                print("✅ Cleanup complete")
            except Exception as e:
                print(f"⚠️ Could not clean up temp files: {e}")


def main():
    """Main entry point."""
    # Validate arguments
    params = validate_arguments(sys.argv)
    
    if params is None:
        sys.exit(1)
    
    # Create the mashup
    success = create_mashup(
        params['singer_name'],
        params['num_videos'],
        params['audio_duration'],
        params['output_file']
    )
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
