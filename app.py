import os
import tempfile
from flask import Flask, render_template, request, send_file, flash, redirect, url_for
import yt_dlp

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/download")
def download():
    url = request.form.get("url", "").strip()
    if not url or not ("instagram.com/" in url):
        flash("Cole um link válido do Instagram.")
        return redirect(url_for("index"))

    # Downloads only public/accessible content. This does not bypass private accounts
    # or Instagram access controls. Instagram may still require authentication or block
    # automated requests, so availability is not guaranteed.
    temp_dir = tempfile.mkdtemp(prefix="reel_")
    output_template = os.path.join(temp_dir, "%(id)s.%(ext)s")
    options = {
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "outtmpl": output_template,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 25,
        "max_filesize": 300 * 1024 * 1024,
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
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
    except Exception:
        flash("Não foi possível obter esse Reel. O Instagram pode exigir autenticação, limitar o acesso ou o link pode não estar disponível. Tente outro Reel público.")
        return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
