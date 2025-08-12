# AI-Powered Resume Screening System - Deployment Guide

## Overview
This guide provides step-by-step instructions to deploy the AI-Powered Resume Screening System on AWS using CloudFormation and the provided components.

## Prerequisites

### AWS Account Setup
1. **AWS Account**: Ensure you have an active AWS account with appropriate permissions
2. **AWS CLI**: Install and configure AWS CLI with your credentials
3. **Required Permissions**: Your AWS user/role should have permissions for:
   - CloudFormation (create/update/delete stacks)
   - S3 (create buckets, upload objects)
   - Lambda (create/update functions)
   - API Gateway (create/manage APIs)
   - DynamoDB (create/manage tables)
   - IAM (create/manage roles and policies)
   - Textract and Comprehend services

### Tools Required
- AWS CLI v2.x
- Python 3.11 (for Lambda function development)
- zip utility (for packaging Lambda functions)

## Deployment Steps

### Step 1: Prepare Lambda Function Packages

First, create deployment packages for each Lambda function:

```bash
# Create a deployment directory
mkdir resume-screening-deployment
cd resume-screening-deployment

# Create Lambda packages directory
mkdir lambda-packages

# Package Resume Processor Function
mkdir lambda-packages/resume-processor
cp ../lambda-functions/resume-processor.py lambda-packages/resume-processor/index.py
cd lambda-packages/resume-processor
zip -r ../resume-processor.zip .
cd ../..

# Package Presigned URL Generator Function
mkdir lambda-packages/presigned-url-generator
cp ../lambda-functions/presigned-url-generator.py lambda-packages/presigned-url-generator/index.py
cd lambda-packages/presigned-url-generator
zip -r ../presigned-url-generator.zip .
cd ../..

# Package Results Retriever Function
mkdir lambda-packages/results-retriever
cp ../lambda-functions/results-retriever.py lambda-packages/results-retriever/index.py
cd lambda-packages/results-retriever
zip -r ../results-retriever.zip .
cd ../..
```

### Step 2: Create S3 Bucket for Lambda Code

Create an S3 bucket to store Lambda function code:

```bash
# Replace 'your-unique-bucket-name' with a unique bucket name
aws s3 mb s3://your-lambda-code-bucket-unique-name --region us-east-1

# Upload Lambda packages
aws s3 cp lambda-packages/resume-processor.zip s3://your-lambda-code-bucket-unique-name/
aws s3 cp lambda-packages/presigned-url-generator.zip s3://your-lambda-code-bucket-unique-name/
aws s3 cp lambda-packages/results-retriever.zip s3://your-lambda-code-bucket-unique-name/
```

### Step 3: Update CloudFormation Template

Update the CloudFormation template to use your S3 bucket for Lambda code:

1. Open `cloudformation-template.yaml`
2. Replace the `ZipFile` properties in Lambda functions with `S3Bucket` and `S3Key`:

```yaml
# For each Lambda function, replace the Code section:
Code:
  S3Bucket: your-lambda-code-bucket-unique-name
  S3Key: resume-processor.zip  # Use appropriate file name for each function
```

### Step 4: Deploy CloudFormation Stack

Deploy the infrastructure using CloudFormation:

```bash
# Deploy the stack (replace stack-name and region as needed)
aws cloudformation create-stack \
    --stack-name resume-screening-system \
    --template-body file://../cloudformation-template.yaml \
    --parameters ParameterKey=ProjectName,ParameterValue=resume-screening-system \
                 ParameterKey=Environment,ParameterValue=prod \
    --capabilities CAPABILITY_NAMED_IAM \
    --region us-east-1

# Monitor deployment status
aws cloudformation describe-stacks \
    --stack-name resume-screening-system \
    --region us-east-1 \
    --query 'Stacks[0].StackStatus'
```

### Step 5: Update Lambda Function Code

After stack creation, update Lambda functions with actual code:

```bash
# Get function names from stack outputs
aws cloudformation describe-stacks \
    --stack-name resume-screening-system \
    --region us-east-1 \
    --query 'Stacks[0].Outputs'

# Update each function
aws lambda update-function-code \
    --function-name resume-screening-system-resume-processor-prod \
    --zip-file fileb://lambda-packages/resume-processor.zip \
    --region us-east-1

aws lambda update-function-code \
    --function-name resume-screening-system-presigned-url-generator-prod \
    --zip-file fileb://lambda-packages/presigned-url-generator.zip \
    --region us-east-1

aws lambda update-function-code \
    --function-name resume-screening-system-results-retriever-prod \
    --zip-file fileb://lambda-packages/results-retriever.zip \
    --region us-east-1
```

### Step 6: Configure Frontend

1. Get the API Gateway URL from CloudFormation outputs:

```bash
aws cloudformation describe-stacks \
    --stack-name resume-screening-system \
    --region us-east-1 \
    --query 'Stacks[0].Outputs[?OutputKey==`APIGatewayURL`].OutputValue' \
    --output text
```

2. Update `website/app.js` with your API endpoint:

```javascript
const CONFIG = {
    apiEndpoint: 'https://your-api-id.execute-api.us-east-1.amazonaws.com/prod',
    region: 'us-east-1'
};
```

### Step 7: Deploy Frontend to S3

Upload the website files to your S3 website bucket:

```bash
# Get website bucket name
WEBSITE_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name resume-screening-system \
    --region us-east-1 \
    --query 'Stacks[0].Outputs[?OutputKey==`WebsiteBucketName`].OutputValue' \
    --output text)

# Upload website files
aws s3 sync ../website/ s3://$WEBSITE_BUCKET/ --delete

# Set proper content types
aws s3 cp s3://$WEBSITE_BUCKET/index.html s3://$WEBSITE_BUCKET/index.html --content-type "text/html"
aws s3 cp s3://$WEBSITE_BUCKET/app.js s3://$WEBSITE_BUCKET/app.js --content-type "application/javascript"
aws s3 cp s3://$WEBSITE_BUCKET/styles.css s3://$WEBSITE_BUCKET/styles.css --content-type "text/css"
```

### Step 8: Test the Deployment

1. Get website URL:
```bash
aws cloudformation describe-stacks \
    --stack-name resume-screening-system \
    --region us-east-1 \
    --query 'Stacks[0].Outputs[?OutputKey==`WebsiteURL`].OutputValue' \
    --output text
```

2. Visit the website URL and test resume upload functionality

## Configuration Options

### Environment Variables

The system uses the following environment variables in Lambda functions:

- `RESULTS_TABLE`: DynamoDB table name for storing results
- `RESUMES_BUCKET`: S3 bucket name for resume storage
- `ENVIRONMENT`: Environment identifier (dev/staging/prod)

### Scaling Configuration

For production workloads, consider:

1. **Lambda Concurrency**: Set reserved concurrency for Lambda functions
2. **DynamoDB**: Configure auto-scaling for read/write capacity
3. **API Gateway**: Set up throttling and caching
4. **CloudFront**: Use CloudFront for better performance and caching

## Monitoring and Logging

### CloudWatch Logs
- Lambda function logs are automatically sent to CloudWatch
- Log groups are created with naming pattern: `/aws/lambda/function-name`

### Monitoring Setup
```bash
# Create CloudWatch dashboard
aws logs create-log-group --log-group-name /aws/lambda/resume-processor --region us-east-1
aws logs create-log-group --log-group-name /aws/lambda/presigned-url-generator --region us-east-1
aws logs create-log-group --log-group-name /aws/lambda/results-retriever --region us-east-1
```

## Security Considerations

### S3 Security
- Resume bucket uses private access with presigned URLs
- Website bucket allows public read access only
- CORS is configured for cross-origin requests

### API Security
- API Gateway uses AWS IAM for service-to-service calls
- CORS headers are configured for web access
- Consider adding API keys or authentication for production

### Data Privacy
- Resumes are stored in private S3 bucket
- DynamoDB table includes point-in-time recovery
- Consider implementing data retention policies

## Troubleshooting

### Common Issues

1. **Lambda Function Timeout**
   - Increase timeout in CloudFormation template
   - Monitor CloudWatch logs for processing time

2. **CORS Issues**
   - Verify API Gateway CORS configuration
   - Check that OPTIONS method is properly configured

3. **File Upload Failures**
   - Verify S3 bucket permissions
   - Check file size limits (10MB default)
   - Validate file types in frontend

4. **Processing Errors**
   - Check CloudWatch logs for Lambda functions
   - Verify Textract and Comprehend service limits
   - Monitor DynamoDB throttling

### Debugging Commands

```bash
# Check Lambda function logs
aws logs describe-log-streams --log-group-name /aws/lambda/resume-processor

# Test API endpoints
curl -X POST https://your-api-id.execute-api.region.amazonaws.com/prod/upload-url \
  -H "Content-Type: application/json" \
  -d '{"filename": "test.pdf"}'

# Check DynamoDB items
aws dynamodb scan --table-name resume-screening-system-resume-results-prod
```

## Cost Optimization

### Estimated Costs (Monthly)
- **Lambda**: ~$0.20 per 1M requests
- **S3 Storage**: ~$0.023 per GB
- **DynamoDB**: ~$0.25 per GB stored
- **API Gateway**: ~$3.50 per million requests
- **Textract**: ~$1.50 per 1K pages
- **Comprehend**: ~$0.0001 per unit (100 chars)

### Cost Reduction Tips
1. Set up S3 lifecycle policies for old resume files
2. Use DynamoDB on-demand billing for variable workloads
3. Implement Lambda function optimization
4. Monitor and set up billing alerts

## Updates and Maintenance

### Updating Lambda Functions
```bash
# Update function code
aws lambda update-function-code \
    --function-name function-name \
    --zip-file fileb://new-code.zip

# Update function configuration
aws lambda update-function-configuration \
    --function-name function-name \
    --timeout 300
```

### Stack Updates
```bash
# Update CloudFormation stack
aws cloudformation update-stack \
    --stack-name resume-screening-system \
    --template-body file://updated-template.yaml \
    --capabilities CAPABILITY_NAMED_IAM
```

This completes the deployment guide for the AI-Powered Resume Screening System. The system is now ready for production use with proper monitoring, security, and scalability considerations.