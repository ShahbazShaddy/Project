"""
Quick start script to run the Resume Analyzer Chatbot API
"""
import uvicorn

if __name__ == "__main__":
    print("=" * 50)
    print("🚀 Starting Resume Analyzer Chatbot API")
    print("=" * 50)
    print("\n📚 API Documentation will be available at:")
    print("   - Swagger UI: http://localhost:8000/docs")
    print("   - ReDoc: http://localhost:8000/redoc")
    print("\n🔗 API Base URL: http://localhost:8000")
    print("\n⚠️  Make sure you have:")
    print("   1. Created .env file with required credentials")
    print("   2. Set up Supabase database")
    print("   3. Added Groq API key")
    print("\n" + "=" * 50 + "\n")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
