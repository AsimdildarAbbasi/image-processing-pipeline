import boto3
import time

INPUT_BUCKET  = 'awss3asiminputbucket'
OUTPUT_BUCKET = 'awss3asimoutputbucket'
TEST_FILE     = 'test_image.jpg'  # Put any JPG in the same folder

s3 = boto3.client('s3', region_name='us-east-1')

print(f'Uploading {TEST_FILE} to {INPUT_BUCKET}...')
s3.upload_file(TEST_FILE, INPUT_BUCKET, TEST_FILE)
print('Upload done. Waiting 8 seconds for Lambda to process...')

time.sleep(8)

# Check compressed file exists
try:
    s3.head_object(Bucket=OUTPUT_BUCKET, Key=f'compressed/{TEST_FILE}')
    print('PASS: Compressed image found in output bucket')
except:
    print('FAIL: Compressed image NOT found')

# Check thumbnail exists
try:
    s3.head_object(Bucket=OUTPUT_BUCKET, Key=f'thumbnails/{TEST_FILE}')
    print('PASS: Thumbnail found in output bucket')
except:
    print('FAIL: Thumbnail NOT found')

print('Test complete. Check CloudWatch logs for Lambda execution details.')
