import yt_dlp
import os

def download_youtube_video(url, output_path="downloads"):
    os.makedirs(output_path, exist_ok=True)

    ydl_opts = {
        "format": "best[ext=mp4]/best",
        "outtmpl": f"{output_path}/%(title)s.%(ext)s",
        "noplaylist": True,
        "quiet": False,
        "listresolutions": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        print("✅ Download completed successfully")

    except Exception as e:
        print(f"❌ Error: {e}")



# url = input("Enter YouTube URL: ").strip()
# download_youtube_video(url)
