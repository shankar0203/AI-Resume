# AI-Powered Resume Screening System

A production-grade, cloud-native resume screening platform built on AWS that automatically extracts and analyzes resume content using advanced AI services.

## 🚀 Features

### Core Functionality
- **Secure File Upload**: Direct-to-S3 uploads using presigned URLs
- **AI-Powered Text Extraction**: Uses AWS Textract for accurate OCR
- **Intelligent Analysis**: Leverages AWS Comprehend for natural language processing
- **Real-time Results**: Live polling system for instant feedback
- **Responsive UI**: Modern, mobile-friendly interface

### AI Capabilities
- **Skills Detection**: Automatically identifies technical skills and frameworks
- **Experience Level Assessment**: Determines candidate seniority (Entry/Junior/Mid/Senior)
- **Entity Recognition**: Extracts companies, organizations, and key entities
- **Sentiment Analysis**: Analyzes overall tone and confidence level
- **Key Phrase Extraction**: Identifies important strengths and achievements

## 🏗️ Architecture

### AWS Services Used
- **Amazon S3**: Secure file storage and static website hosting
- **AWS Lambda**: Serverless compute for processing logic
- **Amazon API Gateway**: RESTful API endpoints
- **Amazon DynamoDB**: NoSQL database for results storage
- **AWS Textract**: Document text extraction
- **AWS Comprehend**: Natural language processing
- **Amazon CloudFront**: Global content delivery (optional)

### System Flow
1. **File Upload**: User uploads resume via web interface
2. **Presigned URL**: API Gateway generates secure S3 upload URL
3. **Direct Upload**: File uploads directly to S3 bucket
4. **Trigger Processing**: S3 event triggers Lambda function
5. **AI Analysis**: Textract extracts text, Comprehend analyzes content
6. **Store Results**: Analysis results saved to DynamoDB
7. **Live Updates**: Frontend polls for results and displays analysis

## 📁 Project Structure

```
/
├── cloudformation-template.yaml    # Complete AWS infrastructure
├── lambda-functions/              # Lambda function source code
│   ├── resume-processor.py       # Main AI processing logic
│   ├── presigned-url-generator.py # Secure upload URL generation
│   └── results-retriever.py      # Results API endpoint
├── website/                      # Static frontend application
│   ├── index.html               # Main HTML structure
│   ├── app.js                  # JavaScript application logic
│   └── styles.css              # Responsive CSS styling
├── deployment-instructions.md   # Detailed deployment guide
└── README.md                   # This file
```

## 🛠️ Quick Start

### Prerequisites
- AWS Account with appropriate permissions
- AWS CLI v2.x installed and configured
- Basic knowledge of AWS CloudFormation

### Deployment Steps

1. **Clone the Repository**
   ```bash
   git clone <repository-url>
   cd ai-resume-screening-system
   ```

2. **Deploy Infrastructure**
   ```bash
   aws cloudformation create-stack \
       --stack-name resume-screening-system \
       --template-body file://cloudformation-template.yaml \
       --capabilities CAPABILITY_NAMED_IAM \
       --region us-east-1
   ```

3. **Update Lambda Functions** (see deployment-instructions.md for details)

4. **Configure Frontend** with API endpoint from CloudFormation outputs

5. **Upload Website** to S3 bucket for static hosting

For detailed deployment instructions, see [deployment-instructions.md](deployment-instructions.md).

## 🎯 Usage

### For Recruiters
1. Visit the deployed website
2. Upload resume files (PDF, DOC, DOCX)
3. Wait for AI analysis (typically 10-30 seconds)
4. Review comprehensive insights including:
   - Technical skills inventory
   - Experience level assessment
   - Previous organizations
   - Key strengths and achievements
   - Overall candidate sentiment

### Supported File Formats
- **PDF**: Portable Document Format files
- **DOC**: Microsoft Word 97-2003 documents
- **DOCX**: Microsoft Word 2007+ documents

### File Size Limits
- Maximum file size: 10MB
- Recommended: Under 5MB for optimal processing speed

## 🔧 Configuration

### Environment Variables
```bash
# Lambda Functions
RESULTS_TABLE=resume-results-table-name
RESUMES_BUCKET=resumes-storage-bucket
ENVIRONMENT=prod

# Frontend
API_ENDPOINT=https://api-id.execute-api.region.amazonaws.com/prod
```

### AWS Service Limits
- **Textract**: 5 requests per second (default)
- **Comprehend**: 20 requests per second (default)
- **Lambda**: 1000 concurrent executions (default)
- **API Gateway**: 10,000 requests per second (default)

## 🔐 Security Features

### Data Protection
- **Encryption in Transit**: All API communications use HTTPS
- **Encryption at Rest**: S3 and DynamoDB use server-side encryption
- **Access Control**: IAM roles with least-privilege permissions
- **Private Storage**: Resume files stored in private S3 bucket

### API Security
- **CORS Configuration**: Proper cross-origin resource sharing setup
- **Presigned URLs**: Time-limited, secure upload URLs
- **Input Validation**: File type and size validation
- **Error Handling**: Secure error messages without data exposure

## 📊 Monitoring & Analytics

### CloudWatch Integration
- **Lambda Logs**: Automatic logging for all functions
- **Metrics**: Request counts, duration, error rates
- **Alarms**: Set up alerts for failure thresholds
- **Dashboards**: Custom monitoring views

### Performance Metrics
- **Upload Success Rate**: Track successful file uploads
- **Processing Time**: Monitor AI analysis duration
- **Error Rates**: Identify and resolve issues quickly
- **User Engagement**: Frontend interaction analytics

## 💰 Cost Optimization

### Estimated Monthly Costs (1000 resumes)
- **Lambda**: ~$2-5 (execution time dependent)
- **S3 Storage**: ~$1-3 (based on file sizes)
- **DynamoDB**: ~$1-2 (data storage)
- **API Gateway**: ~$3-4 (request volume)
- **Textract**: ~$15-20 (document processing)
- **Comprehend**: ~$5-10 (text analysis)

**Total**: ~$27-44 per month for 1000 resumes

### Cost Reduction Tips
1. **S3 Lifecycle**: Auto-delete old resume files
2. **DynamoDB On-Demand**: Pay only for usage
3. **Lambda Optimization**: Reduce memory and execution time
4. **CloudFront Caching**: Reduce API Gateway costs

## 🚀 Scaling for Production

### High-Volume Considerations
- **Lambda Concurrency**: Reserve capacity for consistent performance
- **DynamoDB Auto-scaling**: Handle variable read/write loads
- **S3 Transfer Acceleration**: Improve global upload speeds
- **CloudFront Distribution**: Reduce latency worldwide

### Enterprise Features
- **Authentication**: Add user management and access control
- **Batch Processing**: Handle multiple resumes simultaneously
- **Custom Models**: Train domain-specific AI models
- **Integration APIs**: Connect with ATS systems
- **Audit Logging**: Comprehensive activity tracking

## 🧪 Testing

### API Testing
```bash
# Test presigned URL generation
curl -X POST https://api-id.execute-api.region.amazonaws.com/prod/upload-url \
  -H "Content-Type: application/json" \
  -d '{"filename": "test-resume.pdf"}'

# Test results retrieval
curl "https://api-id.execute-api.region.amazonaws.com/prod/results?resumeId=test-id"
```

### Frontend Testing
1. **File Upload**: Test various file types and sizes
2. **Progress Tracking**: Verify real-time status updates
3. **Results Display**: Check all analysis components render
4. **Error Handling**: Test with invalid files and network issues

## 🤝 Contributing

### Development Setup
1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Make changes and test thoroughly
4. Commit changes (`git commit -m 'Add amazing feature'`)
5. Push to branch (`git push origin feature/amazing-feature`)
6. Open Pull Request

### Code Standards
- **Python**: Follow PEP 8 style guidelines
- **JavaScript**: Use ES6+ features with proper error handling
- **CSS**: Maintain consistent naming and structure
- **Documentation**: Update README and comments for changes

## 📞 Support

### Common Issues
- **Upload Failures**: Check file format and size limits
- **Processing Delays**: Monitor AWS service status
- **CORS Errors**: Verify API Gateway configuration
- **Permission Errors**: Review IAM role policies

### Getting Help
- **Documentation**: Check deployment-instructions.md
- **AWS Support**: Use AWS Support Center
- **Community**: Stack Overflow with 'aws-lambda' tag
- **Issues**: GitHub Issues for bug reports

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **AWS**: For providing comprehensive cloud services
- **Textract Team**: Advanced document processing capabilities
- **Comprehend Team**: Natural language processing excellence
- **Open Source Community**: For tools and libraries used

---

**Built with ❤️ using AWS Cloud Services**

For detailed deployment instructions and troubleshooting, see [deployment-instructions.md](deployment-instructions.md).