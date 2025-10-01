# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project Overview

This is the mcap_query_app repository - an **MCAP Explorer web application** that provides a comprehensive tool for uploading, parsing, querying, and exporting MCAP (Message Capture) files. The application enables users to:

- **Upload MCAP files** and automatically parse metadata (date range, car model, event type, location, channels, driver, etc.)
- **Search and query** stored MCAP files using various search parameters
- **Export selected files** in multiple formats (.mcap, .csv, .csv omni, .csv tvn, .ld)

The repository currently contains a Next.js frontend application located in the `front_end/` directory.

## Project Structure

- `front_end/` - Next.js 15 frontend application with React 19
  - `src/app/` - Next.js App Router structure
    - `layout.js` - Root layout component with font configuration
    - `page.js` - Main homepage component
    - `globals.css` - Global CSS with Tailwind and custom CSS variables
  - Configuration files: `next.config.mjs`, `eslint.config.mjs`, `postcss.config.mjs`

## Technology Stack

### Frontend (Current Implementation)
- **Frontend Framework**: Next.js 15.5.4 with App Router
- **React**: Version 19.1.0
- **Styling**: Tailwind CSS v4 with PostCSS
- **Build Tool**: Turbopack (Next.js's bundler)
- **Linting**: ESLint with Next.js configuration
- **Fonts**: Geist Sans and Geist Mono (Google Fonts)
- Poetry for dependecy managment

### Full Stack Architecture (Planned)
- **Frontend**: Next.js (React-based SPA)
- **Backend**: Django REST Framework (Python)
- **Database**: MongoDB (for metadata storage)
- **File Storage**: Raw MCAP files stored in defined directory structure
- **Background Tasks**: Celery + Redis (for parsing and export processing)
- **Message Queue**: Redis (task queue for Celery)

## Development Commands

All development commands should be run from the `front_end/` directory:

### Core Development
```bash
# Start development server with Turbopack
cd front_end && npm run dev

# Build for production with Turbopack
cd front_end && npm run build

# Start production server
cd front_end && npm start

# Run linting
cd front_end && npm run lint
```

### Package Management
```bash
# Install dependencies
cd front_end && npm install

# Install a new dependency
cd front_end && npm install <package-name>

# Install a new dev dependency
cd front_end && npm install --save-dev <package-name>
```

## Development Notes

- The application uses **Turbopack** for both development and production builds (--turbopack flag)
- The frontend uses the **App Router** pattern (not Pages Router)
- **Path aliasing** is configured: `@/*` maps to `./src/*`
- The app includes **dark mode support** via CSS custom properties
- **Font optimization** is handled automatically via next/font/google

## Application Features

### File Upload & Processing
- Upload MCAP files via web interface
- Backend parses summary metadata automatically:
  - Date range
  - Car model
  - Event type
  - Location
  - Available channels
  - Driver information
  - GPS data preview
- Metadata stored in MongoDB with file path references

### Search & Query Capabilities
Users can query MCAP files using multiple search parameters:
- Date range filtering
- Car model selection
- Event type categorization
- Event location filtering
- Channel availability
- Driver-based searches
- Search results return metadata previews

### Export Functionality
Supported export formats:
- `.mcap` (original format)
- `.csv` (standard CSV export)
- `.csv (omni)` (Omni-specific CSV format)
- `.csv (tvn)` (TVN-specific CSV format)
- `.ld` (custom format)
- Files are converted, zipped, and made downloadable

## Architecture Considerations

- **Current State**: Basic Next.js frontend starter template
- **Target Architecture**: Full-stack application with separate frontend/backend
- **Data Flow**: Frontend → Django REST API → MongoDB + File System
- **Processing**: Asynchronous background tasks via Celery for heavy operations
- **Scalability**: Redis-backed task queue for handling concurrent file processing
- Uses modern React patterns with functional components and hooks

## Important File Locations

- Main application entry: `front_end/src/app/page.js`
- Root layout: `front_end/src/app/layout.js`  
- Global styles: `front_end/src/app/globals.css`
- Next.js config: `front_end/next.config.mjs`
- ESLint config: `front_end/eslint.config.mjs`
- TypeScript/JavaScript config: `front_end/jsconfig.json`

## Testing

Currently, no test framework is configured. When adding tests, consider:
- Jest + React Testing Library for unit/integration tests
- Playwright for E2E tests (Next.js has built-in support)

## Development Roadmap

### Backend Development (Django)
```bash
# Backend setup commands (when implemented)
python manage.py runserver     # Start Django development server
python manage.py migrate        # Run database migrations
python manage.py createsuperuser # Create admin user
celery -A project worker --loglevel=info  # Start Celery worker
redis-server                    # Start Redis server
```

### Key Components to Implement

#### Backend (Django REST Framework)
- MCAP file parsing and metadata extraction
- MongoDB integration for metadata storage
- File upload and storage management
- REST API endpoints for search/query operations
- Export format conversion utilities
- Celery tasks for background processing

**Coding Standards for Backend Development:**
- **Modular Architecture**: Code should be organized into logical modules and packages
- **Class-Based Design**: Use classes for services, serializers, views, and utilities
- **Readable Code**: Clear naming conventions, comprehensive docstrings, and inline comments
- **Best Practices**: Follow PEP 8, Django conventions, and DRF patterns
- **Separation of Concerns**: Distinct layers for models, services, serializers, and views
- **Error Handling**: Comprehensive exception handling with meaningful error messages
- **Type Hints**: Use Python type hints for better code documentation and IDE support

#### Frontend Enhancements
- File upload interface with drag-and-drop
- Advanced search/filter components
- Results table with sorting and pagination
- Export options selection interface
- Real-time processing status updates
- Data visualization components for GPS previews

#### Infrastructure
- MongoDB database setup and schema design
- Redis configuration for Celery task queue
- File system organization for MCAP storage
- Error handling and logging systems
- API authentication and rate limiting

### Development Priorities
1. **Backend API Development**: Django REST Framework setup
2. **Database Schema**: MongoDB collections for metadata
3. **File Processing**: MCAP parsing and metadata extraction
4. **Frontend Integration**: Connect Next.js to Django API
5. **Background Tasks**: Celery setup for export processing
6. **Export Pipeline**: Multi-format conversion capabilities
