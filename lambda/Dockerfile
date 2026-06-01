# Use the official AWS Lambda Python base image
# This is the EXACT same environment Lambda runs in on AWS
FROM public.ecr.aws/lambda/python:3.11

# Copy and install dependencies
COPY requirements.txt .
RUN pip install -r requirements.txt --target /var/task

# Copy the Lambda function
COPY handler.py /var/task/

# Set the handler
CMD ["handler.lambda_handler"]