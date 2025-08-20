# Overview

This is a Streamlit-based documentation site profiler application that uses the Portia AI SDK to map, extract, and summarize content from documentation websites. The application allows users to input a website URL and generates comprehensive reports about the site's structure, content, and key topics. It's designed to help users quickly understand and analyze documentation sites by leveraging AI-powered content extraction and summarization capabilities.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Application Framework
- **Frontend**: Streamlit web application providing a simple user interface for URL input and report generation
- **Core Engine**: Portia AI SDK integration for web crawling, content extraction, and AI-powered analysis
- **Architecture Pattern**: Single-file Streamlit application with modular utility functions

## Data Flow
- User inputs documentation website URL through Streamlit interface
- Application validates URL format and checks for required API keys
- PortiaProfiler class initializes with available LLM provider
- Website mapping discovers important pages and navigation structure
- Content extraction and AI summarization generates comprehensive reports
- Results displayed in Streamlit interface with export capabilities

## AI Integration
- **Multi-Provider Support**: Automatic detection and configuration of available LLM providers (OpenAI, Anthropic, Mistral, Google)
- **Fallback Strategy**: Graceful provider selection based on available API keys
- **Content Analysis**: AI-powered summarization and topic extraction from website content

## Error Handling
- URL validation with proper scheme and netloc checking
- API key validation with clear error messaging
- Exception handling throughout the profiling pipeline
- User-friendly error display in Streamlit interface

# External Dependencies

## AI/ML Services
- **Portia AI SDK**: Core AI agent framework for web browsing and content analysis
- **OpenAI API**: Optional LLM provider for content processing
- **Anthropic API**: Optional LLM provider alternative
- **Mistral API**: Optional LLM provider alternative  
- **Google API**: Optional LLM provider alternative

## Web Framework
- **Streamlit**: Web application framework for user interface and interaction

## Utilities
- **urllib.parse**: URL validation and parsing
- **traceback**: Error logging and debugging
- **json**: Data serialization for report formatting
- **re**: Regular expression processing for text formatting