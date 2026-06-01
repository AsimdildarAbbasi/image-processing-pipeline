import boto3
import json
import os
import psycopg2
from PIL import Image
import io
import uuid
from datetime import datetime

# ─── AWS clients ────────────────────────────────────────────────────────────
# boto3 automatically uses the IAM role attached to Lambda — no keys needed
s3 = boto3.client('s3')

# ─── Environment variables ───────────────────────────────────────────────────
# These are set in Lambda's configuration, NOT hardcoded here
OUTPUT_BUCKET = os.environ['OUTPUT_BUCKET']
DB_HOST       = os.environ['DB_HOST']
DB_NAME       = os.environ['DB_NAME']
DB_USER       = os.environ['DB_USER']
DB_PASS       = os.environ['DB_PASS']

# ─── Main handler ────────────────────────────────────────────────────────────
def lambda_handler(event, context):
    """
    AWS calls this function when an image is uploaded to S3.
    'event' contains info about the upload (bucket name, file key).
    """
    # Parse the S3 event to get bucket and file info
    record        = event['Records'][0]
    source_bucket = record['s3']['bucket']['name']
    key           = record['s3']['object']['key']  # e.g. 'photo.jpg'

    print(f'Processing: {key} from bucket: {source_bucket}')

    # ── Step 1: Download the image from S3 ──────────────────────────────────
    response   = s3.get_object(Bucket=source_bucket, Key=key)
    image_data = response['Body'].read()

    original_size = len(image_data)  # in bytes

    # Open image with Pillow
    img           = Image.open(io.BytesIO(image_data))
    original_dims = img.size  # (width, height) tuple

    # Convert to RGB if needed (PNG with transparency, CMYK, etc.)
    if img.mode not in ('RGB', 'L'):
        img = img.convert('RGB')

    # ── Step 2: Compress the image ────────────────────────────────────────────
    compressed_buf = io.BytesIO()
    img.save(
        compressed_buf,
        format='JPEG',
        quality=75,      # 75% quality — good balance of size vs quality
        optimize=True    # Extra optimization pass
    )
    compressed_buf.seek(0)  # Reset buffer position to start

    # ── Step 3: Create 200x200 thumbnail ─────────────────────────────────────
    thumb = img.copy()
    thumb.thumbnail((200, 200))  # Pillow resizes maintaining aspect ratio

    thumb_buf = io.BytesIO()
    thumb.save(thumb_buf, format='JPEG', quality=85)
    thumb_buf.seek(0)

    # ── Step 4: Upload both to output bucket ──────────────────────────────────
    output_key = f'compressed/{key}'
    thumb_key  = f'thumbnails/{key}'

    s3.put_object(
        Bucket      = OUTPUT_BUCKET,
        Key         = output_key,
        Body        = compressed_buf.getvalue(),
        ContentType = 'image/jpeg'
    )
    s3.put_object(
        Bucket      = OUTPUT_BUCKET,
        Key         = thumb_key,
        Body        = thumb_buf.getvalue(),
        ContentType = 'image/jpeg'
    )

    compressed_size = len(compressed_buf.getvalue())
    savings_pct     = round((1 - compressed_size / original_size) * 100, 1)

    print(f'Compressed: {original_size} bytes -> {compressed_size} bytes ({savings_pct}% saved)')

    # ── Step 5: Save metadata to RDS ─────────────────────────────────────────
    save_metadata(
        filename      = key,
        orig_size     = original_size,
        comp_size     = compressed_size,
        dims          = original_dims,
        out_key       = output_key,
        thumb_key     = thumb_key
    )

    return {
        'statusCode': 200,
        'body': json.dumps({
            'file'        : key,
            'original_kb' : round(original_size / 1024, 1),
            'compressed_kb': round(compressed_size / 1024, 1),
            'savings_pct' : savings_pct
        })
    }


# ─── Database helper ─────────────────────────────────────────────────────────
def save_metadata(filename, orig_size, comp_size, dims, out_key, thumb_key):
    """
    Inserts one row into the image_metadata table in RDS PostgreSQL.
    Called after every successful processing.
    """
    conn = psycopg2.connect(
        host     = DB_HOST,
        database = DB_NAME,
        user     = DB_USER,
        password = DB_PASS,
        port     = 5432,
        connect_timeout = 10
    )

    cur = conn.cursor()
    cur.execute(
        '''
        INSERT INTO image_metadata
          (id, filename, original_size_bytes, compressed_size_bytes,
           width, height, output_key, thumbnail_key, processed_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ''',
        (
            str(uuid.uuid4()),
            filename,
            orig_size,
            comp_size,
            dims[0],   # width
            dims[1],   # height
            out_key,
            thumb_key,
            datetime.utcnow()
        )
    )

    conn.commit()
    cur.close()
    conn.close()
    print(f'Metadata saved for: {filename}')
