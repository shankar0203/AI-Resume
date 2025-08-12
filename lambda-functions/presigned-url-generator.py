import json
import boto3
import uuid
import os
from datetime import datetime, timedelta

# Initialize AWS clients
s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

# Environment variables
RESUMES_BUCKET = os.environ['RESUMES_BUCKET']
RESULTS_TABLE = os.environ['RESULTS_TABLE']
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'prod')

def lambda_handler(event, context):
    """
    Generate presigned URL for secure file uploads to S3
    """
    try:
        # Parse request body
        if event.get('body'):
            body = json.loads(event['body'])
        else:
            body = event
        
        # Get filename from request
        filename = body.get('filename')
        if not filename:
            return {
                'statusCode': 400,
                'headers': get_cors_headers(),
                'body': json.dumps({
                    'error': 'Filename is required'
                })
            }
        
        # Validate file type
        allowed_extensions = ['.pdf', '.doc', '.docx']
        file_extension = os.path.splitext(filename)[1].lower()
        
        if file_extension not in allowed_extensions:
            return {
                'statusCode': 400,
                'headers': get_cors_headers(),
                'body': json.dumps({
                    'error': f'Invalid file type. Allowed types: {", ".join(allowed_extensions)}'
                })
            }
        
        # Generate unique resume ID
        resume_id = str(uuid.uuid4())
        
        # Create S3 key with resume ID
        s3_key = f"resumes/{resume_id}/{filename}"
        
        # Generate presigned URL for PUT operation
        presigned_url = s3.generate_presigned_url(
            'put_object',
            Params={
                'Bucket': RESUMES_BUCKET,
                'Key': s3_key,
                'ContentType': get_content_type(file_extension),
                'Metadata': {
                    'resumeId': resume_id,
                    'originalFilename': filename,
                    'uploadTimestamp': datetime.utcnow().isoformat()
                }
            },
            ExpiresIn=3600  # URL expires in 1 hour
        )
        
        # Create initial record in DynamoDB
        create_initial_record(resume_id, filename, s3_key)
        
        # Return presigned URL and resume ID
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps({
                'resumeId': resume_id,
                'uploadUrl': presigned_url,
                's3Key': s3_key,
                'expiresIn': 3600,
                'message': 'Presigned URL generated successfully'
            })
        }
        
    except Exception as e:
        print(f"Error generating presigned URL: {str(e)}")
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }

def get_content_type(file_extension):
    """Get appropriate content type based on file extension"""
    content_types = {
        '.pdf': 'application/pdf',
        '.doc': 'application/msword',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    }
    return content_types.get(file_extension, 'application/octet-stream')

def create_initial_record(resume_id, filename, s3_key):
    """Create initial record in DynamoDB to track upload"""
    try:
        table = dynamodb.Table(RESULTS_TABLE)
        
        item = {
            'resumeId': resume_id,
            'uploadTimestamp': datetime.utcnow().isoformat(),
            'status': 'uploaded',
            'fileName': filename,
            's3Key': s3_key,
            'message': 'File uploaded, processing will begin shortly',
            'environment': ENVIRONMENT,
            'createdAt': datetime.utcnow().isoformat()
        }
        
        table.put_item(Item=item)
        print(f"Created initial record for resume: {resume_id}")
        
    except Exception as e:
        print(f"Error creating initial record: {str(e)}")
        # Don't fail the entire request if we can't create the record
        pass

def get_cors_headers():
    """Return CORS headers for cross-origin requests"""
    return {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
        'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS'
    }