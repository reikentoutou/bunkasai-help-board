import io
import os
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from azure.core.exceptions import AzureError
from flask import Flask, abort, jsonify, request, send_file, send_from_directory, url_for
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.exceptions import RequestEntityTooLarge

from storage import AzureBoard, LocalBoard

SITE = Path(__file__).with_name("site")
JAPAN = ZoneInfo("Asia/Tokyo")
CATEGORIES = {"help", "lend", "question"}
IMAGE_LIMIT = 3 * 1024 * 1024


def clean_image(upload):
    content = upload.stream.read(IMAGE_LIMIT + 1)
    if len(content) > IMAGE_LIMIT:
        raise ValueError("画像は3 MB以内にしてください。")
    try:
        with Image.open(io.BytesIO(content), formats=("JPEG", "PNG", "WEBP")) as source:
            if source.width * source.height > 16_000_000:
                raise ValueError("画像の解像度が大きすぎます。")
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((1200, 1200))
            # Re-encode pixels and omit the original metadata.
            output = io.BytesIO()
            image.save(output, "WEBP", quality=80)
            return output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise ValueError("JPEG・PNG・WebPの画像を選んでください。") from error


def create_app(local_path=None):
    app = Flask(__name__, static_folder=None)
    app.config["MAX_CONTENT_LENGTH"] = IMAGE_LIMIT + 32 * 1024
    account = os.environ.get("BOARD_STORAGE_ACCOUNT")
    board = AzureBoard(account) if account and local_path is None else LocalBoard(
        local_path or os.environ.get("BOARD_LOCAL_DB", Path(app.instance_path) / "board.sqlite")
    )

    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Content-Security-Policy",
                                    "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        return response

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_error):
        return jsonify(error="画像は3 MB以内にしてください。"), 413

    @app.errorhandler(AzureError)
    def azure_error(error):
        app.logger.error("Azure Storage request failed (%s)", type(error).__name__)
        return jsonify(error="保存先に接続できません。しばらくしてから再試行してください。"), 503

    @app.get("/")
    @app.get("/demo/")
    def index():
        return send_from_directory(SITE, "index.html")

    @app.get("/assets/<path:name>")
    @app.get("/demo/assets/<path:name>")
    def assets(name):
        mimetype = "text/javascript" if name.endswith(".mjs") else None
        return send_from_directory(SITE / "assets", name, mimetype=mimetype)

    def public_post(post):
        result = {field: post[field] for field in ("title", "body", "category", "deadline")}
        if post["has_image"]:
            result["imageUrl"] = url_for("post_image", post_id=post["id"])
        return result

    @app.get("/api/posts")
    def list_posts():
        response = jsonify(posts=[public_post(post) for post in board.posts()], imagesEnabled=True)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/api/posts")
    def create_post():
        if request.headers.get("Sec-Fetch-Site") == "cross-site":
            return jsonify(error="掲示板のページから投稿してください。"), 403
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        category = request.form.get("category", "")
        deadline = request.form.get("deadline", "")
        if not (1 <= len(title) <= 60 and 1 <= len(body) <= 500):
            return jsonify(error="タイトルは60文字、本文は500文字以内で入力してください。"), 400
        if category not in CATEGORIES:
            return jsonify(error="カテゴリを選んでください。"), 400
        try:
            parsed = datetime.strptime(deadline, "%Y-%m-%dT%H:%M").replace(tzinfo=JAPAN)
            now = datetime.now(JAPAN)
            if parsed.strftime("%Y-%m-%dT%H:%M") != deadline or not now < parsed <= now + timedelta(days=365):
                raise ValueError
        except ValueError:
            return jsonify(error="期限は現在から1年以内の未来の日時を指定してください。"), 400

        image = None
        upload = request.files.get("image")
        if upload:
            try:
                image = clean_image(upload)
            except ValueError as error:
                return jsonify(error=str(error)), 400
        # Azure Table orders rows by key, so an inverted timestamp puts newest posts first.
        latest_first = 9_999_999_999_999 - time.time_ns() // 1_000_000
        post = {
            "id": f"{latest_first:013d}-{uuid4().hex}",
            "title": title,
            "body": body,
            "category": category,
            "deadline": deadline,
            "has_image": bool(image),
        }
        board.save(post, image)
        return jsonify(post=public_post(post)), 201

    @app.get("/media/<post_id>.webp")
    def post_image(post_id):
        if not re.fullmatch(r"[0-9]{13}-[0-9a-f]{32}", post_id):
            abort(404)
        data = board.image(post_id)
        if data is None:
            abort(404)
        return send_file(io.BytesIO(data), mimetype="image/webp", max_age=3600)

    return app
