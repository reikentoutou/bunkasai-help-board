import sqlite3
from contextlib import closing
from itertools import islice
from pathlib import Path

from azure.core.exceptions import AzureError, ResourceNotFoundError
from azure.data.tables import TableClient
from azure.identity import ManagedIdentityCredential
from azure.storage.blob import BlobServiceClient, ContentSettings


class LocalBoard:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS posts (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    category TEXT NOT NULL,
                    deadline TEXT NOT NULL,
                    image BLOB
                )
            """)

    def posts(self):
        with closing(sqlite3.connect(self.path)) as connection:
            connection.row_factory = sqlite3.Row
            return [dict(row) for row in connection.execute("""
                SELECT id, title, body, category, deadline, image IS NOT NULL AS has_image
                FROM posts ORDER BY id LIMIT 100
            """)]

    def save(self, post, image):
        with closing(sqlite3.connect(self.path)) as connection, connection:
            connection.execute("""
                INSERT INTO posts(id, title, body, category, deadline, image)
                VALUES (:id, :title, :body, :category, :deadline, :image)
            """, {**post, "image": image})

    def image(self, post_id):
        with closing(sqlite3.connect(self.path)) as connection:
            row = connection.execute("SELECT image FROM posts WHERE id = ?", (post_id,)).fetchone()
            return row[0] if row else None


class AzureBoard:
    def __init__(self, account):
        credential = ManagedIdentityCredential()
        self.table = TableClient(
            endpoint=f"https://{account}.table.core.windows.net",
            table_name="BoardPosts",
            credential=credential,
        )
        self.images = BlobServiceClient(
            f"https://{account}.blob.core.windows.net", credential=credential,
        ).get_container_client("post-images")

    def posts(self):
        entities = self.table.query_entities("PartitionKey eq 'posts'", results_per_page=100)
        return [
            {
                "id": entity["RowKey"],
                "title": entity["title"],
                "body": entity["body"],
                "category": entity["category"],
                "deadline": entity["deadline"],
                "has_image": entity["has_image"],
            }
            for entity in islice(entities, 100)
        ]

    def save(self, post, image):
        if image:
            self.images.upload_blob(
                f"{post['id']}.webp", image,
                content_settings=ContentSettings(content_type="image/webp"),
            )
        entity = {field: post[field] for field in ("title", "body", "category", "deadline")}
        try:
            self.table.create_entity({
                "PartitionKey": "posts",
                "RowKey": post["id"],
                **entity,
                "has_image": bool(image),
            })
        except AzureError as error:
            # A timeout may arrive after Azure commits the insert.
            try:
                self.table.get_entity("posts", post["id"])
            except ResourceNotFoundError:
                if image:
                    self.images.delete_blob(f"{post['id']}.webp")
                raise error

    def image(self, post_id):
        try:
            return self.images.download_blob(f"{post_id}.webp").readall()
        except ResourceNotFoundError:
            return None
