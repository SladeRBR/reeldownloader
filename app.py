
import os
import re
import tempfile
import shutil
import subprocess
from urllib.parse import urlparse

import requests
import imageio_ffmpeg
import yt_dlp
import instaloader

from flask import (
    Flask,
    render_template,
    request,
    send_file,
    flash,
    redirect,
    url_for,
    after_this_request
)

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def extrair_shortcode(url):
    partes = urlparse(url).path.strip("/").split("/")

    for tipo in ("reel", "reels", "p"):
        if tipo in partes:
            indice = partes.index(tipo)
            if indice + 1 < len(partes):
                return partes[indice + 1]

    raise ValueError("Não foi possível identificar o Reel.")


def verificar_audio(caminho):
    comando = [
        FFMPEG,
        "-hide_banner",
        "-i", caminho,
        "-map", "0:a:0",
        "-f", "null",
        "-"
    ]

    resultado = subprocess.run(
        comando,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=60
    )

    return resultado.returncode == 0


def metodo_ytdlp(url, pasta):
    modelo = os.path.join(pasta, "%(id)s.%(ext)s")

    opcoes = {
        "format": "bestvideo+bestaudio/best",
        "merge_output_format": "mp4",
        "ffmpeg_location": FFMPEG,
        "outtmpl": modelo,
        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,
        "socket_timeout": 30,
        "max_filesize": 300 * 1024 * 1024
    }

    with yt_dlp.YoutubeDL(opcoes) as ydl:
        info = ydl.extract_info(url, download=True)
        arquivo = ydl.prepare_filename(info)

        base, _ = os.path.splitext(arquivo)
        mp4 = base + ".mp4"

        if os.path.exists(mp4):
            arquivo = mp4

    if not os.path.exists(arquivo):
        raise RuntimeError("O yt-dlp não gerou o arquivo.")

    if not verificar_audio(arquivo):
        raise RuntimeError("O yt-dlp baixou o vídeo sem áudio.")

    return arquivo


def metodo_instaloader(url, pasta):
    shortcode = extrair_shortcode(url)

    loader = instaloader.Instaloader(
        quiet=False,
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        save_metadata=False
    )

    post = instaloader.Post.from_shortcode(
        loader.context,
        shortcode
    )

    if not post.is_video:
        raise RuntimeError("A publicação não contém vídeo.")

    video_url = post.video_url

    if not video_url:
        raise RuntimeError("O Instaloader não encontrou o vídeo.")

    destino = os.path.join(pasta, "instagram-original.mp4")

    resposta = requests.get(
        video_url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://www.instagram.com/"
        },
        stream=True,
        timeout=(20, 120)
    )

    resposta.raise_for_status()

    tamanho = 0
    limite = 300 * 1024 * 1024

    with open(destino, "wb") as arquivo:
        for bloco in resposta.iter_content(chunk_size=1024 * 1024):
            if not bloco:
                continue

            tamanho += len(bloco)

            if tamanho > limite:
                raise RuntimeError("O vídeo ultrapassou o limite de 300 MB.")

            arquivo.write(bloco)

    if tamanho == 0:
        raise RuntimeError("O arquivo recebido está vazio.")

    if not verificar_audio(destino):
        raise RuntimeError(
            "O Instaloader encontrou o vídeo, mas ele não contém áudio."
        )

    return destino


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

    try:
        print("INICIANDO DOWNLOAD PELO YT-DLP")

        try:
            arquivo = metodo_ytdlp(url, temp_dir)
            print("YT-DLP CONSEGUIU BAIXAR VÍDEO COM ÁUDIO.")

        except Exception as erro:
            print("FALHA NO YT-DLP:", repr(erro))
            print("TENTANDO SEGUNDO MÉTODO: INSTALOADER")

            # Remove possíveis arquivos incompletos da primeira tentativa.
            for nome in os.listdir(temp_dir):
                caminho = os.path.join(temp_dir, nome)

                if os.path.isfile(caminho):
                    os.remove(caminho)

            arquivo = metodo_instaloader(url, temp_dir)
            print("INSTALOADER CONSEGUIU BAIXAR VÍDEO COM ÁUDIO.")

        @after_this_request
        def remover_arquivos(response):
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception as erro:
                print("ERRO AO LIMPAR TEMPORÁRIOS:", repr(erro))

            return response

        return send_file(
            arquivo,
            as_attachment=True,
            download_name="instagram-reel.mp4",
            mimetype="video/mp4"
        )

    except Exception as erro:
        print("ERRO FINAL NO DOWNLOAD:", repr(erro))
        shutil.rmtree(temp_dir, ignore_errors=True)

        flash(
            "Não foi possível baixar esse Reel com áudio. "
            "Verifique os logs do servidor."
        )

        return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
