// Configuration - Replace with your actual API endpoint
const CONFIG = {
    apiEndpoint: 'https://your-api-gateway-id.execute-api.region.amazonaws.com/prod',
    region: 'us-east-1'
};

// Global variables
let selectedFile = null;
let currentResumeId = null;
let pollingInterval = null;

// DOM elements
const fileUploadArea = document.getElementById('fileUploadArea');
const fileInput = document.getElementById('fileInput');
const selectedFileDiv = document.getElementById('selectedFile');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const removeFileBtn = document.getElementById('removeFile');
const uploadBtn = document.getElementById('uploadBtn');
const progressContainer = document.getElementById('progressContainer');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const resultsSection = document.getElementById('resultsSection');
const resultsContainer = document.getElementById('resultsContainer');

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    initializeEventListeners();
});

function initializeEventListeners() {
    // File upload area events
    fileUploadArea.addEventListener('click', () => fileInput.click());
    fileUploadArea.addEventListener('dragover', handleDragOver);
    fileUploadArea.addEventListener('dragleave', handleDragLeave);
    fileUploadArea.addEventListener('drop', handleDrop);
    
    // File input change
    fileInput.addEventListener('change', handleFileSelect);
    
    // Remove file button
    removeFileBtn.addEventListener('click', clearSelectedFile);
    
    // Upload button
    uploadBtn.addEventListener('click', handleUpload);
}

// Navigation functions
function scrollToUpload() {
    document.getElementById('upload').scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start' 
    });
}

function scrollToFeatures() {
    document.getElementById('features').scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start' 
    });
}

// File handling functions
function handleDragOver(e) {
    e.preventDefault();
    fileUploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    fileUploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    fileUploadArea.classList.remove('dragover');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

function handleFile(file) {
    // Validate file type
    const allowedTypes = [
        'application/pdf',
        'application/msword',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
    ];
    
    if (!allowedTypes.includes(file.type)) {
        showError('Please select a PDF, DOC, or DOCX file.');
        return;
    }
    
    // Validate file size (10MB limit)
    const maxSize = 10 * 1024 * 1024; // 10MB in bytes
    if (file.size > maxSize) {
        showError('File size must be less than 10MB.');
        return;
    }
    
    selectedFile = file;
    displaySelectedFile(file);
}

function displaySelectedFile(file) {
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);
    
    fileUploadArea.style.display = 'none';
    selectedFileDiv.style.display = 'flex';
    uploadBtn.style.display = 'flex';
}

function clearSelectedFile() {
    selectedFile = null;
    fileInput.value = '';
    
    fileUploadArea.style.display = 'block';
    selectedFileDiv.style.display = 'none';
    uploadBtn.style.display = 'none';
    
    // Clear any existing results
    hideResults();
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// Upload handling
async function handleUpload() {
    if (!selectedFile) {
        showError('Please select a file first.');
        return;
    }
    
    try {
        // Disable upload button
        uploadBtn.disabled = true;
        uploadBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Uploading...';
        
        // Show progress container
        showProgress('Getting upload URL...');
        
        // Step 1: Get presigned URL
        const urlResponse = await getPresignedUrl(selectedFile.name);
        
        if (!urlResponse.success) {
            throw new Error(urlResponse.error || 'Failed to get upload URL');
        }
        
        currentResumeId = urlResponse.data.resumeId;
        
        // Step 2: Upload file to S3
        updateProgress(25, 'Uploading file...');
        
        const uploadResponse = await uploadFileToS3(
            urlResponse.data.uploadUrl, 
            selectedFile
        );
        
        if (!uploadResponse.success) {
            throw new Error('Failed to upload file');
        }
        
        // Step 3: Start polling for results
        updateProgress(50, 'Processing resume...');
        startResultsPolling(currentResumeId);
        
    } catch (error) {
        console.error('Upload error:', error);
        showError(error.message || 'Upload failed. Please try again.');
        resetUploadState();
    }
}

async function getPresignedUrl(filename) {
    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/upload-url`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ filename: filename })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || `HTTP error! status: ${response.status}`);
        }
        
        return { success: true, data: data };
    } catch (error) {
        console.error('Error getting presigned URL:', error);
        return { success: false, error: error.message };
    }
}

async function uploadFileToS3(presignedUrl, file) {
    try {
        const response = await fetch(presignedUrl, {
            method: 'PUT',
            body: file,
            headers: {
                'Content-Type': file.type
            }
        });
        
        if (!response.ok) {
            throw new Error(`Upload failed with status: ${response.status}`);
        }
        
        return { success: true };
    } catch (error) {
        console.error('Error uploading to S3:', error);
        return { success: false, error: error.message };
    }
}

// Results polling
function startResultsPolling(resumeId) {
    // Initial delay before first poll
    setTimeout(() => {
        pollResults(resumeId);
        
        // Start periodic polling
        pollingInterval = setInterval(() => {
            pollResults(resumeId);
        }, 3000); // Poll every 3 seconds
    }, 2000);
}

async function pollResults(resumeId) {
    try {
        const response = await fetch(`${CONFIG.apiEndpoint}/results?resumeId=${resumeId}`);
        const data = await response.json();
        
        if (!response.ok) {
            if (response.status === 404) {
                // Resume not found, continue polling
                return;
            }
            throw new Error(data.error || `HTTP error! status: ${response.status}`);
        }
        
        handleResultsUpdate(data);
        
    } catch (error) {
        console.error('Error polling results:', error);
        // Continue polling on error, but show warning after several failures
    }
}

function handleResultsUpdate(data) {
    const status = data.status;
    
    if (status === 'processing' || status === 'uploaded') {
        // Still processing
        updateProgress(75, data.message || 'Processing resume...');
        
    } else if (status === 'completed') {
        // Processing complete
        updateProgress(100, 'Analysis complete!');
        
        // Stop polling
        if (pollingInterval) {
            clearInterval(pollingInterval);
            pollingInterval = null;
        }
        
        // Hide progress and show results
        setTimeout(() => {
            hideProgress();
            displayResults(data);
        }, 1000);
        
    } else if (status === 'error') {
        // Error occurred
        if (pollingInterval) {
            clearInterval(pollingInterval);
            pollingInterval = null;
        }
        
        hideProgress();
        showError(data.error || 'An error occurred during processing');
        resetUploadState();
    }
}

// Progress handling
function showProgress(message) {
    progressContainer.style.display = 'block';
    progressText.textContent = message;
    progressFill.style.width = '0%';
}

function updateProgress(percentage, message) {
    progressFill.style.width = percentage + '%';
    if (message) {
        progressText.textContent = message;
    }
}

function hideProgress() {
    progressContainer.style.display = 'none';
}

// Results display
function displayResults(data) {
    const results = data.analysisResults || {};
    
    let html = `
        <div class="result-card">
            <div class="result-header">
                <h3><i class="fas fa-file-alt"></i> ${data.fileName}</h3>
                <div class="status-badge status-${data.status}">${data.status.toUpperCase()}</div>
            </div>
    `;
    
    // Summary
    if (data.summary) {
        html += `
            <div class="result-section">
                <h3><i class="fas fa-clipboard-list"></i> Summary</h3>
                <p>${data.summary}</p>
            </div>
        `;
    }
    
    // Experience Level
    if (results.experience_level) {
        html += `
            <div class="result-section">
                <h3><i class="fas fa-chart-line"></i> Experience Level</h3>
                <div class="experience-level">
                    <span class="skill-tag">${results.experience_level}</span>
                </div>
            </div>
        `;
    }
    
    // Technical Skills
    if (results.skills && results.skills.length > 0) {
        html += `
            <div class="result-section">
                <h3><i class="fas fa-cogs"></i> Technical Skills</h3>
                <div class="skills-list">
        `;
        
        results.skills.forEach(skill => {
            html += `<span class="skill-tag">${skill}</span>`;
        });
        
        html += `
                </div>
            </div>
        `;
    }
    
    // Key Phrases
    if (results.key_phrases && results.key_phrases.length > 0) {
        html += `
            <div class="result-section">
                <h3><i class="fas fa-key"></i> Key Strengths</h3>
                <div class="skills-list">
        `;
        
        results.key_phrases.slice(0, 8).forEach(phrase => {
            html += `<span class="skill-tag">${phrase.text}</span>`;
        });
        
        html += `
                </div>
            </div>
        `;
    }
    
    // Entities (Organizations)
    if (results.entities && results.entities.length > 0) {
        const organizations = results.entities.filter(entity => 
            entity.type === 'ORGANIZATION' || entity.type === 'PERSON'
        ).slice(0, 5);
        
        if (organizations.length > 0) {
            html += `
                <div class="result-section">
                    <h3><i class="fas fa-building"></i> Organizations & People</h3>
                    <div class="entities-list">
            `;
            
            organizations.forEach(entity => {
                html += `
                    <div class="entity-item">
                        <span>${entity.text}</span>
                        <span class="entity-type">${entity.type}</span>
                    </div>
                `;
            });
            
            html += `
                    </div>
                </div>
            `;
        }
    }
    
    // Sentiment Analysis
    if (results.sentiment) {
        const sentiment = results.sentiment;
        const sentimentClass = sentiment.sentiment.toLowerCase();
        const sentimentIcon = getSentimentIcon(sentiment.sentiment);
        
        html += `
            <div class="result-section">
                <h3><i class="fas fa-heart"></i> Overall Tone</h3>
                <div class="sentiment-indicator sentiment-${sentimentClass}">
                    <i class="fas fa-${sentimentIcon} sentiment-icon"></i>
                    <div>
                        <strong>${sentiment.sentiment}</strong>
                        <p>This resume demonstrates a ${sentimentClass} and professional tone.</p>
                    </div>
                </div>
            </div>
        `;
    }
    
    html += '</div>';
    
    resultsContainer.innerHTML = html;
    showResults();
}

function getSentimentIcon(sentiment) {
    switch(sentiment.toLowerCase()) {
        case 'positive': return 'smile';
        case 'negative': return 'frown';
        case 'neutral': return 'meh';
        case 'mixed': return 'question';
        default: return 'meh';
    }
}

function showResults() {
    resultsSection.style.display = 'block';
    resultsSection.scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start' 
    });
}

function hideResults() {
    resultsSection.style.display = 'none';
    resultsContainer.innerHTML = '';
}

// Error handling
function showError(message) {
    // Create error notification
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-notification';
    errorDiv.style.cssText = `
        position: fixed;
        top: 100px;
        right: 20px;
        background: #fee2e2;
        border: 1px solid #fecaca;
        color: #991b1b;
        padding: 1rem 1.5rem;
        border-radius: 10px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
        z-index: 1000;
        max-width: 400px;
        animation: slideIn 0.3s ease;
    `;
    
    errorDiv.innerHTML = `
        <div style="display: flex; align-items: center; gap: 0.5rem;">
            <i class="fas fa-exclamation-triangle"></i>
            <span>${message}</span>
            <button onclick="this.parentElement.parentElement.remove()" 
                    style="background: none; border: none; color: #991b1b; margin-left: auto; cursor: pointer;">
                <i class="fas fa-times"></i>
            </button>
        </div>
    `;
    
    document.body.appendChild(errorDiv);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (errorDiv.parentElement) {
            errorDiv.remove();
        }
    }, 5000);
}

function resetUploadState() {
    uploadBtn.disabled = false;
    uploadBtn.innerHTML = '<i class="fas fa-upload"></i> Upload and Analyze';
    
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
    
    currentResumeId = null;
}

// Add CSS for animations
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    .error-notification {
        animation: slideIn 0.3s ease;
    }
`;
document.head.appendChild(style);