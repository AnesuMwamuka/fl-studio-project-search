# FL Studio Project Search System

## Overview

This is a Flask-based web application that scans, parses, and indexes FL Studio project files (.flp) to enable comprehensive search functionality. The system extracts metadata from FL Studio projects including plugins, samples, and project information, and provides a web interface for searching through the indexed content.

## User Preferences

Preferred communication style: Simple, everyday language.
Target user: Beginner in Python programming.
Documentation style: Detailed step-by-step guides with extensive code comments.
Platform focus: Windows desktop application preferred over web version.

## System Architecture

### Backend Architecture
- **Framework**: Flask web framework with SQLAlchemy ORM
- **Database**: SQLite (configurable via environment variables)
- **File Processing**: Custom FL Studio project file parser
- **Audio Analysis**: Optional librosa integration for audio fingerprinting

### Frontend Architecture
- **Template Engine**: Jinja2 templates with Bootstrap 5 dark theme
- **Styling**: Custom CSS with FL Studio-inspired color scheme
- **JavaScript**: Vanilla JS with Bootstrap components for interactivity

### Data Storage Solutions
- **Primary Database**: SQLite with SQLAlchemy ORM
- **Models**: Project, ProjectPlugin, ProjectSample, ScanSession
- **Connection Pooling**: Configured for production use with pool recycling

## Key Components

### 1. FL Studio File Parser (`flp_parser.py`)
- Parses binary FL Studio project files
- Extracts metadata like title, artist, BPM, plugins, and samples
- Handles FL Studio's proprietary file format structure

### 2. Audio Fingerprinting (`audio_fingerprint.py`)
- Optional audio analysis using librosa
- Generates MFCC (Mel-frequency cepstral coefficients) fingerprints
- Enables similar audio sample detection and matching

### 3. Project Scanner (`scanner.py`)
- Recursively scans directories for FL Studio projects
- Manages scanning sessions with progress tracking
- Processes projects and extracts metadata into database

### 4. Database Models (`models.py`)
- **Project**: Core project metadata and file information
- **ProjectPlugin**: VST/plugin information per project
- **ProjectSample**: Audio sample and loop information
- **ScanSession**: Tracks scanning operations and statistics

### 5. Web Interface (`routes.py`, templates/)
- Dashboard with statistics and recent scans
- Search interface with filtering options
- Directory scanning management
- Results display with project details

## Data Flow

1. **Scanning Phase**:
   - User initiates directory scan via web interface
   - Scanner finds all .flp files recursively
   - Each project file is parsed for metadata
   - Audio samples are optionally fingerprinted
   - Data is stored in SQLite database

2. **Search Phase**:
   - User enters search query via web interface
   - System searches across projects, plugins, and samples
   - Results are ranked and paginated
   - Similar audio samples can be matched via fingerprints

3. **Display Phase**:
   - Search results show project details
   - Plugin and sample information is displayed
   - File paths and metadata are accessible

## External Dependencies

### Required Dependencies
- Flask: Web framework
- SQLAlchemy: Database ORM
- Bootstrap 5: Frontend CSS framework
- Feather Icons: UI icons

### Optional Dependencies
- librosa: Audio analysis and fingerprinting
- numpy: Numerical computations for audio processing

### Environment Variables
- `SESSION_SECRET`: Flask session encryption key
- `DATABASE_URL`: Database connection string (defaults to SQLite)

## Deployment Strategy

### Development
- Flask development server on port 5000
- SQLite database with automatic table creation
- Debug mode enabled with detailed logging

### Production Considerations
- Environment-based configuration for database and secrets
- Database connection pooling configured
- Static file serving via CDN links (Bootstrap, icons)
- Logging configured for debugging and monitoring

### Database Schema
The system uses a relational schema with proper foreign key relationships:
- Projects contain multiple plugins and samples
- Cascade deletion ensures data consistency
- Indexes on frequently searched fields for performance

### File Handling
- Supports scanning of nested directory structures
- Handles file system errors gracefully
- Tracks parsing success/failure rates
- Optional audio file processing with fallback when librosa unavailable