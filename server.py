from flask import Flask, request, jsonify
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/api/fetch", methods=["POST"])
def fetch_video():
    data = request.get_json() or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"status": "error", "message": "No URL provided"}), 400

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats = info.get("formats", [])

            video_options = {}
            audio_best = None

            for f in formats:
                f_url = f.get("url")
                if not f_url:
                    continue

                # অডিও (MP3/M4A)
                if f.get("vcodec") == "none" and f.get("acodec") != "none":
                    abr = f.get("abr") or 0
                    if not audio_best or abr > audio_best["abr"]:
                        audio_best = {
                            "url": f_url,
                            "ext": f.get("ext", "m4a"),
                            "abr": abr,
                        }

                # ভিডিও + অডিও একসাথে আছে এমন ফরম্যাট
                height = f.get("height")
                if f.get("vcodec") != "none" and f.get("acodec") != "none" and height:
                    for target in [480, 720, 1080, 1440]:
                        if height <= target and str(target) not in video_options:
                            video_options[str(target)] = {
                                "url": f_url,
                                "ext": f.get("ext", "mp4"),
                                "height": height,
                            }

            fallback_url = info.get("url")
            if not video_options and fallback_url:
                video_options["720"] = {"url": fallback_url, "ext": "mp4", "height": 720}

            return jsonify({
                "status": "ok",
                "title": info.get("title", "Video"),
                "thumbnail": info.get("thumbnail"),
                "duration": info.get("duration"),
                "previewUrl": fallback_url or (video_options.get("720") or next(iter(video_options.values()), {})).get("url"),
                "videos": video_options,
                "audio": audio_best,
            })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)