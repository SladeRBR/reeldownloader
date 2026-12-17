import imageio_ffmpeg
import os
import tempfile
import shutil
from flask import Flask, render_template, request, send_file, flash, redirect, url_for
import yt_dlp

app = Flask(__name__)
import imageio_ffmpeg

os.environ["PATH"] += os.pathsep + os.path.dirname(imageio_ffmpeg.get_ffmpeg_exe())
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/download")
def download():
    url = request.form.get("url", "").strip()

    if not url or "instagram.com/" not in url:
        flash("Cole um link válido do Instagram.")
        return redirect(url_for("index"))

    if not shutil.which("ffmpeg"):
        flash("O servidor está sem FFmpeg. Não é possível combinar áudio e vídeo.")
        return redirect(url_for("index"))

    temp_dir = tempfile.mkdtemp(prefix="reel_")
    output_template = os.path.join(temp_dir, "%(id)s.%(ext)s")

    options = {
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 30,
        "max_filesize": 300 * 1024 * 1024,
        "postprocessors": [{
            "key": "FFmpegVideoRemuxer",
            "preferedformat": "mp4",
        }],
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            base, _ = os.path.splitext(filename)
            mp4_path = base + ".mp4"
            final_path = mp4_path if os.path.exists(mp4_path) else filename

        if not os.path.exists(final_path):
            raise RuntimeError("Arquivo não encontrado.")

        return send_file(
            final_path,
            as_attachment=True,
            download_name="instagram-reel.mp4",
            mimetype="video/mp4"
        )

    except Exception:
        flash("Não foi possível baixar esse Reel. Tente outro vídeo público.")
        return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
