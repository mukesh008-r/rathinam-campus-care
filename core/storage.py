"""
Cloud storage helper for Rathinam Campus Care.
Uploads validated complaint images to Supabase Storage (bucket 'complaint-images')
and falls back to local uploads/ folder when Supabase credentials are not configured.
"""

import logging
import uuid

from supabase import create_client

from core.theme import get_secret
from core.utils import save_uploaded_image_local

logger = logging.getLogger(__name__)

BUCKET_NAME = "complaint-images"


def upload_complaint_image(image_bytes, file_ext):
    """
    Upload complaint image bytes to Supabase Storage and return the public URL.
    Falls back to saving locally in uploads/ if SUPABASE_URL or SUPABASE_KEY is not set.
    """
    if not image_bytes:
        return ""

    supabase_url = get_secret("SUPABASE_URL")
    supabase_key = get_secret("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        return save_uploaded_image_local(image_bytes, file_ext)

    safe_filename = f"{uuid.uuid4().hex}{file_ext}"
    content_type = "image/png" if file_ext.lower() == ".png" else "image/jpeg"

    try:
        client = create_client(supabase_url, supabase_key)
        client.storage.from_(BUCKET_NAME).upload(
            path=safe_filename,
            file=image_bytes,
            file_options={"content-type": content_type},
        )
        public_url = client.storage.from_(BUCKET_NAME).get_public_url(safe_filename)
        return public_url
    except Exception as exc:
        logger.warning("Supabase Storage upload failed (%s); falling back to local storage.", exc)
        return save_uploaded_image_local(image_bytes, file_ext)
