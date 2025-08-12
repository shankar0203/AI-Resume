import json
import boto3
import uuid
import os
import logging
from datetime import datetime
from urllib.parse import unquote_plus
from decimal import Decimal

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
textract = boto3.client('textract')
comprehend = boto3.client('comprehend')
dynamodb = boto3.resource('dynamodb')
s3 = boto3.client('s3')

# Environment variables
RESULTS_TABLE = os.environ['RESULTS_TABLE']
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'prod')

def lambda_handler(event, context):
    """
    Lambda function triggered by S3 PUT events to process uploaded resumes.
    Extracts text using Textract and analyzes with Comprehend.
    """
    try:
        # Parse S3 event
        for record in event['Records']:
            bucket = record['s3']['bucket']['name']
            key = unquote_plus(record['s3']['object']['key'])
            
            logger.info(f"Processing file: {key} from bucket: {bucket}")
            
            # Extract resumeId from the object key (assuming format: resumes/{resumeId}/filename)
            resume_id = extract_resume_id_from_key(key)
            
            if not resume_id:
                logger.error(f"Could not extract resumeId from key: {key}")
                continue
            
            # Update status to processing
            update_resume_status(resume_id, 'processing', 'Starting resume analysis')
            
            # Extract text from document
            extracted_text = extract_text_from_document(bucket, key)
            
            if not extracted_text:
                update_resume_status(resume_id, 'error', 'Failed to extract text from document')
                continue
            
            # Analyze text with Comprehend
            analysis_results = analyze_text_with_comprehend(extracted_text)
            
            # Save results to DynamoDB
            save_analysis_results(resume_id, key, extracted_text, analysis_results)
            
            logger.info(f"Successfully processed resume: {resume_id}")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Resume processing completed successfully'
            })
        }
        
    except Exception as e:
        logger.error(f"Error processing resume: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }

def extract_resume_id_from_key(key):
    """Extract resumeId from S3 object key"""
    try:
        # Expecting format: resumes/{resumeId}/{filename} or {resumeId}/{filename}
        parts = key.split('/')
        if len(parts) >= 2:
            if parts[0] == 'resumes':
                return parts[1]
            else:
                return parts[0]
        return None
    except:
        return None

def extract_text_from_document(bucket, key):
    """Extract text from document using AWS Textract"""
    try:
        logger.info(f"Extracting text from document: {key}")
        
        # Call Textract to detect document text
        response = textract.detect_document_text(
            Document={
                'S3Object': {
                    'Bucket': bucket,
                    'Name': key
                }
            }
        )
        
        # Extract text from Textract response
        extracted_text = ""
        for block in response['Blocks']:
            if block['BlockType'] == 'LINE':
                extracted_text += block['Text'] + '\n'
        
        logger.info(f"Extracted {len(extracted_text)} characters of text")
        return extracted_text
        
    except Exception as e:
        logger.error(f"Error extracting text: {str(e)}")
        return None

def analyze_text_with_comprehend(text):
    """Analyze text using AWS Comprehend"""
    try:
        logger.info("Analyzing text with Comprehend")
        
        # Limit text length for Comprehend (max 5000 bytes for most operations)
        max_text_length = 4500
        analysis_text = text[:max_text_length] if len(text) > max_text_length else text
        
        results = {}
        
        # Detect key phrases (skills, experience, etc.)
        try:
            key_phrases_response = comprehend.detect_key_phrases(
                Text=analysis_text,
                LanguageCode='en'
            )
            results['key_phrases'] = [
                {
                    'text': phrase['Text'],
                    'score': float(phrase['Score'])
                }
                for phrase in key_phrases_response['KeyPhrases']
                if phrase['Score'] > 0.7  # Only high-confidence phrases
            ]
        except Exception as e:
            logger.warning(f"Key phrases detection failed: {str(e)}")
            results['key_phrases'] = []
        
        # Detect entities (companies, dates, organizations, etc.)
        try:
            entities_response = comprehend.detect_entities(
                Text=analysis_text,
                LanguageCode='en'
            )
            results['entities'] = [
                {
                    'text': entity['Text'],
                    'type': entity['Type'],
                    'score': float(entity['Score'])
                }
                for entity in entities_response['Entities']
                if entity['Score'] > 0.7  # Only high-confidence entities
            ]
        except Exception as e:
            logger.warning(f"Entity detection failed: {str(e)}")
            results['entities'] = []
        
        # Detect sentiment
        try:
            sentiment_response = comprehend.detect_sentiment(
                Text=analysis_text,
                LanguageCode='en'
            )
            results['sentiment'] = {
                'sentiment': sentiment_response['Sentiment'],
                'positive': float(sentiment_response['SentimentScore']['Positive']),
                'negative': float(sentiment_response['SentimentScore']['Negative']),
                'neutral': float(sentiment_response['SentimentScore']['Neutral']),
                'mixed': float(sentiment_response['SentimentScore']['Mixed'])
            }
        except Exception as e:
            logger.warning(f"Sentiment detection failed: {str(e)}")
            results['sentiment'] = {'sentiment': 'NEUTRAL', 'positive': 0.5, 'negative': 0.0, 'neutral': 0.5, 'mixed': 0.0}
        
        # Extract skills and experience level (custom logic)
        skills = extract_skills_from_text(text)
        experience_level = determine_experience_level(text, results.get('entities', []))
        
        results['skills'] = skills
        results['experience_level'] = experience_level
        
        logger.info("Comprehend analysis completed")
        return results
        
    except Exception as e:
        logger.error(f"Error analyzing text with Comprehend: {str(e)}")
        return {}

def extract_skills_from_text(text):
    """Extract technical skills from resume text"""
    # Common technical skills to look for
    technical_skills = [
        'Python', 'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'PHP', 'Ruby', 'Go', 'Rust',
        'React', 'Angular', 'Vue.js', 'Node.js', 'Django', 'Flask', 'Spring', 'Laravel',
        'AWS', 'Azure', 'Google Cloud', 'Docker', 'Kubernetes', 'Jenkins', 'Git', 'GitLab',
        'MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'Elasticsearch',
        'Machine Learning', 'Deep Learning', 'TensorFlow', 'PyTorch', 'Scikit-learn',
        'HTML', 'CSS', 'SQL', 'NoSQL', 'GraphQL', 'REST API', 'Microservices',
        'DevOps', 'CI/CD', 'Agile', 'Scrum', 'Linux', 'Windows', 'MacOS'
    ]
    
    found_skills = []
    text_lower = text.lower()
    
    for skill in technical_skills:
        if skill.lower() in text_lower:
            found_skills.append(skill)
    
    return found_skills

def determine_experience_level(text, entities):
    """Determine experience level based on resume content"""
    text_lower = text.lower()
    
    # Count experience indicators
    senior_indicators = ['senior', 'lead', 'principal', 'architect', 'manager', 'director']
    experience_years = []
    
    # Look for year mentions in entities
    for entity in entities:
        if entity['type'] == 'QUANTITY' and 'year' in entity['text'].lower():
            try:
                # Extract numbers from the entity text
                import re
                numbers = re.findall(r'\d+', entity['text'])
                if numbers:
                    experience_years.append(int(numbers[0]))
            except:
                pass
    
    # Check for senior indicators
    senior_count = sum(1 for indicator in senior_indicators if indicator in text_lower)
    
    # Determine experience level
    max_years = max(experience_years) if experience_years else 0
    
    if senior_count > 0 or max_years >= 8:
        return 'Senior'
    elif max_years >= 4 or 'mid' in text_lower:
        return 'Mid-level'
    elif max_years >= 1 or 'junior' in text_lower:
        return 'Junior'
    else:
        return 'Entry-level'

def save_analysis_results(resume_id, file_key, extracted_text, analysis_results):
    """Save analysis results to DynamoDB"""
    try:
        table = dynamodb.Table(RESULTS_TABLE)
        
        # Convert float values to Decimal for DynamoDB
        def convert_floats(obj):
            if isinstance(obj, list):
                return [convert_floats(item) for item in obj]
            elif isinstance(obj, dict):
                return {key: convert_floats(value) for key, value in obj.items()}
            elif isinstance(obj, float):
                return Decimal(str(obj))
            else:
                return obj
        
        analysis_results_decimal = convert_floats(analysis_results)
        
        item = {
            'resumeId': resume_id,
            'uploadTimestamp': datetime.utcnow().isoformat(),
            'status': 'completed',
            'fileName': file_key.split('/')[-1],
            's3Key': file_key,
            'extractedText': extracted_text[:1000],  # Store first 1000 chars for preview
            'analysisResults': analysis_results_decimal,
            'processedAt': datetime.utcnow().isoformat(),
            'environment': ENVIRONMENT
        }
        
        response = table.put_item(Item=item)
        logger.info(f"Saved analysis results for resume: {resume_id}")
        
    except Exception as e:
        logger.error(f"Error saving analysis results: {str(e)}")
        update_resume_status(resume_id, 'error', f'Failed to save results: {str(e)}')

def update_resume_status(resume_id, status, message=None):
    """Update resume processing status in DynamoDB"""
    try:
        table = dynamodb.Table(RESULTS_TABLE)
        
        update_expression = "SET #status = :status, updatedAt = :updated"
        expression_attribute_names = {'#status': 'status'}
        expression_attribute_values = {
            ':status': status,
            ':updated': datetime.utcnow().isoformat()
        }
        
        if message:
            update_expression += ", message = :message"
            expression_attribute_values[':message'] = message
        
        table.update_item(
            Key={'resumeId': resume_id},
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_attribute_names,
            ExpressionAttributeValues=expression_attribute_values
        )
        
        logger.info(f"Updated status for resume {resume_id}: {status}")
        
    except Exception as e:
        logger.error(f"Error updating resume status: {str(e)}")