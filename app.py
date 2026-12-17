
import imageio_ffmpeg
import os
import tempfile
import yt_dlp

from flask import Flask, render_template, request, send_file, flash, redirect, url_for

app = Flask(__name__)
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

    temp_dir = tempfile.mkdtemp(prefix="reel_")
    output_template = os.path.join(temp_dir, "%(id)s.%(ext)s")

    print("VERSÃO YT-DLP:", yt_dlp.version.__version__)
    print("EXECUTÁVEL FFMPEG:", imageio_ffmpeg.get_ffmpeg_exe())

    options = {
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "verbose": True,
        "socket_timeout": 30,
        "max_filesize": 300 * 1024 * 1024,
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)

            formatos = info.get("formats", [])

            print("DADOS DO REEL:", {
                "id": info.get("id"),
                "extractor": info.get("extractor"),
                "duration": info.get("duration"),
                "format_count": len(formatos),
            })

            print("TODOS OS FORMATOS:")
            for f in formatos:
                print({
                    "format_id": f.get("format_id"),
                    "format": f.get("format"),
                    "ext": f.get("ext"),
                    "protocol": f.get("protocol"),
                    "vcodec": f.get("vcodec"),
                    "acodec": f.get("acodec"),
                    "filesize": f.get("filesize"),
                })

            print("FAIXAS SELECIONADAS:", info.get("requested_downloads"))

            filename = ydl.prepare_filename(info)
            base, _ = os.path.splitext(filename)
            mp4_path = base + ".mp4"
            final_path = mp4_path if os.path.exists(mp4_path) else filename

        if not os.path.exists(final_path):
            raise RuntimeError("O arquivo não foi gerado.")

        return send_file(
            final_path,
            as_attachment=True,
            download_name="instagram-reel.mp4",
            mimetype="video/mp4"
        )

    except Exception as e:
        print("ERRO NO DOWNLOAD:", repr(e))
        flash("Não foi possível baixar esse Reel. Verifique os logs.")
        return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
