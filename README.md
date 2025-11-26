# Resume Analyzer Chatbot Backend

A FastAPI backend with Supabase database that provides AI-powered resume analysis and interview preparation assistance using Groq API.

## Features

- 📄 **Resume Upload & Parsing**: Support for PDF, DOCX, and TXT files
- 🤖 **AI-Powered Analysis**: Comprehensive resume analysis using Groq's LLM
- 💬 **Interactive Chatbot**: Real-time chat with streaming responses
- 🎯 **Interview Preparation**: Get personalized interview tips and preparation advice
- 💡 **Improvement Suggestions**: Specific recommendations for resume enhancement
- 🎙️ **Speech-to-Text**: Transcribe and translate audio using Whisper models
- 🔊 **Text-to-Speech**: Convert text to lifelike audio with 23 different voices
- 🗄️ **Database Integration**: Supabase PostgreSQL with SQLAlchemy ORM
- 📊 **Session Management**: Track chat sessions and conversation history

## Tech Stack

- **Framework**: FastAPI
- **Database**: Supabase (PostgreSQL)
- **ORM**: SQLAlchemy
- **AI/ML**: Groq API (Llama 3.3 70B)
- **Document Processing**: PyPDF2, python-docx

## Project Structure

```
Project/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── config.py               # Configuration and settings
│   ├── database.py             # Database connection and session management
│   ├── models.py               # SQLAlchemy models
│   ├── schemas.py              # Pydantic schemas
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── users.py           # User management endpoints
│   │   ├── resumes.py         # Resume upload and analysis endpoints
│   │   ├── chat.py            # Chat and AI interaction endpoints
│   │   └── speech.py          # Speech-to-text and text-to-speech endpoints
│   ├── services/
│   │   ├── __init__.py
│   │   └── groq_service.py    # Groq API integration
│   └── utils/
│       ├── __init__.py
│       └── resume_parser.py   # Resume text extraction utilities
├── uploads/                    # Uploaded resume files
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd Project
```

### 2. Create virtual environment

```bash
python -m venv venv
venv\Scripts\activate  # On Windows
# source venv/bin/activate  # On Linux/Mac
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up environment variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
copy .env.example .env
```

Edit `.env` with your configuration:

```env
# Supabase Configuration
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_anon_key_here
DATABASE_URL=postgresql://user:password@db.your-project.supabase.co:5432/postgres

# Groq API Configuration
GROQ_API_KEY=your_groq_api_key_here

# Application Configuration
APP_NAME=Resume Analyzer Chatbot
APP_VERSION=1.0.0
DEBUG=True

# Security
SECRET_KEY=your-secret-key-here
```

### 5. Set up Supabase

1. Create a Supabase project at https://supabase.com
2. Get your project URL and anon key from Project Settings > API
3. Get your database connection string from Project Settings > Database
4. Update the `.env` file with these credentials

### 6. Get Groq API Key

1. Sign up at https://console.groq.com
2. Generate an API key
3. Add it to your `.env` file

## Running the Application

### Development Mode

```bash
python app/main.py
```

Or using uvicorn directly:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Interactive Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API Endpoints

### Users

- `POST /api/v1/users/` - Create a new user
- `GET /api/v1/users/{user_id}` - Get user by ID
- `GET /api/v1/users/` - Get all users
- `DELETE /api/v1/users/{user_id}` - Delete a user

### Resumes

- `POST /api/v1/resumes/upload/{user_id}` - Upload a resume
- `GET /api/v1/resumes/{resume_id}` - Get resume by ID
- `GET /api/v1/resumes/user/{user_id}` - Get all resumes for a user
- `POST /api/v1/resumes/analyze` - Analyze a resume
- `DELETE /api/v1/resumes/{resume_id}` - Delete a resume

### Chat

- `POST /api/v1/chat/sessions` - Create a chat session
- `GET /api/v1/chat/sessions/{session_id}` - Get chat session
- `GET /api/v1/chat/sessions/user/{user_id}` - Get user's chat sessions
- `GET /api/v1/chat/messages/{session_id}` - Get chat messages
- `POST /api/v1/chat/message` - Send a message
- `POST /api/v1/chat/message/stream` - Send message with streaming response
- `POST /api/v1/chat/interview-tips` - Get interview tips
- `POST /api/v1/chat/improvements` - Get improvement suggestions
- `DELETE /api/v1/chat/sessions/{session_id}` - Delete a chat session

### Speech

- `POST /speech/transcribe` - Transcribe audio to text
- `POST /speech/translate` - Translate audio to English text
- `POST /speech/text-to-speech` - Convert text to lifelike audio
- `GET /speech/models` - List available Whisper models
- `GET /speech/supported-languages` - List supported languages
- `GET /speech/tts-voices` - List available TTS voices

## Usage Examples

### 1. Create a User

```bash
curl -X POST "http://localhost:8000/api/v1/users/" \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "name": "John Doe"}'
```

### 2. Upload a Resume

```bash
curl -X POST "http://localhost:8000/api/v1/resumes/upload/1" \
  -F "file=@/path/to/resume.pdf"
```

### 3. Analyze Resume

```bash
curl -X POST "http://localhost:8000/api/v1/resumes/analyze" \
  -H "Content-Type: application/json" \
  -d '{"resume_id": 1}'
```

### 4. Create Chat Session

```bash
curl -X POST "http://localhost:8000/api/v1/chat/sessions" \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "resume_id": 1, "title": "Resume Discussion"}'
```

### 5. Send Chat Message

```bash
curl -X POST "http://localhost:8000/api/v1/chat/message" \
  -H "Content-Type: application/json" \
  -d '{"session_id": 1, "message": "How can I improve my resume?"}'
```

### 6. Get Interview Tips

```bash
curl -X POST "http://localhost:8000/api/v1/chat/interview-tips" \
  -H "Content-Type: application/json" \
  -d '{"resume_id": 1, "job_role": "Software Engineer"}'
```

## Database Models

### User
- `id`: Integer (Primary Key)
- `email`: String (Unique)
- `name`: String
- `created_at`: DateTime
- `updated_at`: DateTime

### Resume
- `id`: Integer (Primary Key)
- `user_id`: Integer (Foreign Key)
- `filename`: String
- `file_path`: String
- `content`: Text (Extracted resume text)
- `analysis`: JSON (Analysis results)
- `created_at`: DateTime
- `updated_at`: DateTime

### ChatSession
- `id`: Integer (Primary Key)
- `user_id`: Integer (Foreign Key)
- `resume_id`: Integer (Foreign Key, nullable)
- `title`: String
- `context`: JSON
- `is_active`: Boolean
- `created_at`: DateTime
- `updated_at`: DateTime

### ChatMessage
- `id`: Integer (Primary Key)
- `session_id`: Integer (Foreign Key)
- `role`: String (user/assistant/system)
- `content`: Text
- `metadata`: JSON
- `created_at`: DateTime

## Groq Integration

The application uses Groq's Chat Completions API with the following features:

- **Model**: llama-3.3-70b-versatile
- **Synchronous completions**: For quick responses
- **Asynchronous completions**: For non-blocking operations
- **Streaming**: For real-time response delivery
- **Configurable parameters**: Temperature, max tokens, stop sequences

### Example Groq Usage

```python
from app.services import groq_service

# Synchronous
response = groq_service.create_completion(
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello!"}
    ],
    temperature=0.7,
    max_tokens=1024
)

# Asynchronous
response = await groq_service.create_async_completion(
    messages=[...],
    temperature=0.7
)

# Streaming
async for chunk in groq_service.create_async_streaming_completion(
    messages=[...],
    temperature=0.7
):
    print(chunk, end="")
```

## Error Handling

The API includes comprehensive error handling:

- **400 Bad Request**: Invalid input or file format
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Server-side errors

All errors return JSON with `message` and `detail` fields.

## Security Considerations

1. **File Upload**: 
   - Maximum file size: 10MB
   - Allowed formats: PDF, DOCX, TXT
   - File validation before processing

2. **Environment Variables**: 
   - Never commit `.env` file
   - Use strong secret keys

3. **CORS**: 
   - Configure `allow_origins` for production

4. **Database**: 
   - Use environment variables for credentials
   - Enable SSL for production connections

## Future Enhancements

- [ ] User authentication and authorization (JWT)
- [ ] Rate limiting
- [ ] Caching for frequently accessed data
- [ ] Email notifications
- [ ] Resume templates
- [ ] Job matching recommendations
- [ ] Multi-language support
- [ ] Export chat history
- [ ] Advanced analytics dashboard

## License

MIT License

## Support

For issues or questions, please open an issue on the repository.
