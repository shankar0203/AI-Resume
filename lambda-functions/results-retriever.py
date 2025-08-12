import json
import boto3
import os
from decimal import Decimal

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')

# Environment variables
RESULTS_TABLE = os.environ['RESULTS_TABLE']
ENVIRONMENT = os.environ.get('ENVIRONMENT', 'prod')

def lambda_handler(event, context):
    """
    Retrieve resume analysis results from DynamoDB
    """
    try:
        # Get resumeId from query parameters
        resume_id = None
        
        if event.get('queryStringParameters'):
            resume_id = event['queryStringParameters'].get('resumeId')
        elif event.get('resumeId'):
            resume_id = event['resumeId']
        
        if not resume_id:
            return {
                'statusCode': 400,
                'headers': get_cors_headers(),
                'body': json.dumps({
                    'error': 'resumeId parameter is required'
                })
            }
        
        # Get results from DynamoDB
        table = dynamodb.Table(RESULTS_TABLE)
        
        response = table.get_item(
            Key={'resumeId': resume_id}
        )
        
        if 'Item' not in response:
            return {
                'statusCode': 404,
                'headers': get_cors_headers(),
                'body': json.dumps({
                    'error': 'Resume not found',
                    'resumeId': resume_id
                })
            }
        
        # Convert Decimal objects to regular numbers for JSON serialization
        item = convert_decimals(response['Item'])
        
        # Format response based on status
        if item['status'] == 'completed':
            # Full results with analysis
            response_data = {
                'resumeId': item['resumeId'],
                'status': item['status'],
                'fileName': item.get('fileName', 'Unknown'),
                'uploadTimestamp': item.get('uploadTimestamp'),
                'processedAt': item.get('processedAt'),
                'extractedTextPreview': item.get('extractedText', ''),
                'analysisResults': item.get('analysisResults', {}),
                'summary': generate_summary(item.get('analysisResults', {}))
            }
        elif item['status'] in ['processing', 'uploaded']:
            # Processing status
            response_data = {
                'resumeId': item['resumeId'],
                'status': item['status'],
                'fileName': item.get('fileName', 'Unknown'),
                'uploadTimestamp': item.get('uploadTimestamp'),
                'message': item.get('message', 'Processing in progress...')
            }
        elif item['status'] == 'error':
            # Error status
            response_data = {
                'resumeId': item['resumeId'],
                'status': item['status'],
                'fileName': item.get('fileName', 'Unknown'),
                'uploadTimestamp': item.get('uploadTimestamp'),
                'error': item.get('message', 'Processing failed'),
                'message': 'Resume processing encountered an error'
            }
        else:
            # Unknown status
            response_data = {
                'resumeId': item['resumeId'],
                'status': item['status'],
                'fileName': item.get('fileName', 'Unknown'),
                'message': 'Resume status unknown'
            }
        
        return {
            'statusCode': 200,
            'headers': get_cors_headers(),
            'body': json.dumps(response_data)
        }
        
    except Exception as e:
        print(f"Error retrieving results: {str(e)}")
        return {
            'statusCode': 500,
            'headers': get_cors_headers(),
            'body': json.dumps({
                'error': 'Internal server error',
                'message': str(e)
            })
        }

def convert_decimals(obj):
    """Convert DynamoDB Decimal objects to regular numbers"""
    if isinstance(obj, list):
        return [convert_decimals(item) for item in obj]
    elif isinstance(obj, dict):
        return {key: convert_decimals(value) for key, value in obj.items()}
    elif isinstance(obj, Decimal):
        # Convert to int if it's a whole number, otherwise float
        if obj % 1 == 0:
            return int(obj)
        else:
            return float(obj)
    else:
        return obj

def generate_summary(analysis_results):
    """Generate a human-readable summary of the analysis results"""
    if not analysis_results:
        return "No analysis results available."
    
    summary_parts = []
    
    # Skills summary
    skills = analysis_results.get('skills', [])
    if skills:
        summary_parts.append(f"Technical Skills: {', '.join(skills[:5])}")
        if len(skills) > 5:
            summary_parts.append(f"and {len(skills) - 5} more")
    
    # Experience level
    experience_level = analysis_results.get('experience_level')
    if experience_level:
        summary_parts.append(f"Experience Level: {experience_level}")
    
    # Key entities (companies, organizations)
    entities = analysis_results.get('entities', [])
    companies = [entity['text'] for entity in entities if entity['type'] == 'ORGANIZATION']
    if companies:
        unique_companies = list(set(companies[:3]))  # Remove duplicates, limit to 3
        summary_parts.append(f"Previous Organizations: {', '.join(unique_companies)}")
    
    # Key phrases
    key_phrases = analysis_results.get('key_phrases', [])
    if key_phrases:
        top_phrases = [phrase['text'] for phrase in key_phrases[:3] if phrase['score'] > 0.8]
        if top_phrases:
            summary_parts.append(f"Key Strengths: {', '.join(top_phrases)}")
    
    # Sentiment
    sentiment = analysis_results.get('sentiment', {})
    if sentiment.get('sentiment'):
        sentiment_desc = sentiment['sentiment'].lower()
        if sentiment_desc == 'positive':
            summary_parts.append("Overall tone: Professional and confident")
        elif sentiment_desc == 'neutral':
            summary_parts.append("Overall tone: Professional and factual")
    
    return ". ".join(summary_parts) if summary_parts else "Resume analysis completed successfully."

def get_cors_headers():
    """Return CORS headers for cross-origin requests"""
    return {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token',
        'Access-Control-Allow-Methods': 'GET,POST,PUT,DELETE,OPTIONS'
    }