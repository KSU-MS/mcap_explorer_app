"""
API Views for MCAP Explorer

This module contains Django REST Framework views for handling
MCAP file parsing and analysis requests.
"""

import logging
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .services.mcap_parser import McapParserService, McapParsingError
from .serializers import (
    McapSummarySerializer,
    McapParseRequestSerializer, 
    McapValidationSerializer,
    ChannelSummarySerializer,
    McapFileUploadSerializer,
    ErrorResponseSerializer
)

logger = logging.getLogger(__name__)


class McapParserAPIView(APIView):
    """
    API View for parsing MCAP files and extracting metadata.
    
    This view provides comprehensive MCAP file analysis including:
    - Complete file summary with time range and statistics
    - Channel information and frequencies
    - GPS data preview (if available)
    - File metadata extraction
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.parser_service = McapParserService()
    
    @swagger_auto_schema(
        operation_description="Parse MCAP file and extract comprehensive metadata",
        request_body=McapParseRequestSerializer,
        responses={
            200: McapSummarySerializer,
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    )
    def post(self, request):
        """
        Parse an MCAP file and return comprehensive summary information.
        
        Extracts time range, channels, GPS preview, and metadata from the MCAP file.
        """
        try:
            # Validate request data
            request_serializer = McapParseRequestSerializer(data=request.data)
            if not request_serializer.is_valid():
                return Response(
                    {
                        "error": "Invalid request",
                        "message": "Request validation failed",
                        "details": request_serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            file_path = request_serializer.validated_data['file_path']
            
            # Parse the MCAP file
            summary = self.parser_service.parse_mcap_file(file_path)
            
            # Serialize the response
            response_serializer = McapSummarySerializer(summary)
            
            logger.info(f"Successfully parsed MCAP file: {file_path}")
            return Response(response_serializer.data, status=status.HTTP_200_OK)
            
        except McapParsingError as e:
            logger.error(f"MCAP parsing error: {str(e)}")
            return Response(
                {
                    "error": "Parsing failed",
                    "message": str(e),
                    "details": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except FileNotFoundError as e:
            logger.error(f"File not found: {str(e)}")
            return Response(
                {
                    "error": "File not found",
                    "message": "The specified MCAP file could not be found",
                    "details": str(e)
                },
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Unexpected error parsing MCAP file: {str(e)}")
            return Response(
                {
                    "error": "Internal server error",
                    "message": "An unexpected error occurred while parsing the MCAP file",
                    "details": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class McapChannelsAPIView(APIView):
    """
    API View for getting quick channel summary from MCAP files.
    
    This view provides a lightweight endpoint for getting just the channel
    information without full file parsing.
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.parser_service = McapParserService()
    
    @swagger_auto_schema(
        operation_description="Get channel summary from MCAP file",
        request_body=McapParseRequestSerializer,
        responses={
            200: openapi.Response(
                'Channel summary',
                openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        'channels': openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(type=openapi.TYPE_OBJECT)
                        ),
                        'total_channels': openapi.Schema(type=openapi.TYPE_INTEGER)
                    }
                )
            ),
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    )
    def post(self, request):
        """
        Get a quick summary of channels in an MCAP file.
        
        Returns channel information including topics, encodings, and estimated frequencies.
        """
        try:
            # Validate request data
            request_serializer = McapParseRequestSerializer(data=request.data)
            if not request_serializer.is_valid():
                return Response(
                    {
                        "error": "Invalid request",
                        "message": "Request validation failed",
                        "details": request_serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            file_path = request_serializer.validated_data['file_path']
            
            # Get channel summary
            channels = self.parser_service.get_channel_summary(file_path)
            
            logger.info(f"Retrieved channel summary for MCAP file: {file_path}")
            return Response(
                {
                    "channels": channels,
                    "total_channels": len(channels)
                },
                status=status.HTTP_200_OK
            )
            
        except McapParsingError as e:
            logger.error(f"MCAP parsing error: {str(e)}")
            return Response(
                {
                    "error": "Parsing failed",
                    "message": str(e),
                    "details": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Unexpected error getting channel summary: {str(e)}")
            return Response(
                {
                    "error": "Internal server error",
                    "message": "An unexpected error occurred while getting channel summary",
                    "details": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class McapValidationAPIView(APIView):
    """
    API View for validating MCAP files.
    
    This view provides a lightweight endpoint for checking if a file
    is a valid MCAP file without performing full parsing.
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.parser_service = McapParserService()
    
    @swagger_auto_schema(
        operation_description="Validate if a file is a valid MCAP file",
        request_body=McapParseRequestSerializer,
        responses={
            200: McapValidationSerializer,
            400: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    )
    def post(self, request):
        """
        Validate if a file is a valid MCAP file.
        
        Returns validation status without performing full parsing.
        """
        try:
            # Validate request data
            request_serializer = McapParseRequestSerializer(data=request.data)
            if not request_serializer.is_valid():
                return Response(
                    {
                        "error": "Invalid request",
                        "message": "Request validation failed",
                        "details": request_serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            file_path = request_serializer.validated_data['file_path']
            
            # Validate the MCAP file
            is_valid = self.parser_service.validate_mcap_file(file_path)
            error_message = None if is_valid else "File is not a valid MCAP file"
            
            response_data = {
                "file_path": file_path,
                "is_valid": is_valid,
                "error_message": error_message
            }
            
            logger.info(f"Validated MCAP file: {file_path} - Valid: {is_valid}")
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Unexpected error validating MCAP file: {str(e)}")
            return Response(
                {
                    "error": "Internal server error",
                    "message": "An unexpected error occurred while validating the MCAP file",
                    "details": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class McapFileUploadAPIView(APIView):
    """
    API View for uploading and parsing MCAP files.
    
    This view accepts MCAP file uploads, saves them temporarily,
    and returns the parsed summary information.
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.parser_service = McapParserService()
    
    @swagger_auto_schema(
        operation_description="Upload MCAP file and parse metadata",
        request_body=McapFileUploadSerializer,
        responses={
            200: McapSummarySerializer,
            400: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    )
    def post(self, request):
        """
        Upload an MCAP file and return comprehensive summary information.
        
        Accepts multipart/form-data with an MCAP file and returns parsed metadata.
        """
        import tempfile
        import os
        
        try:
            # Validate request data
            upload_serializer = McapFileUploadSerializer(data=request.data)
            if not upload_serializer.is_valid():
                return Response(
                    {
                        "error": "Invalid request",
                        "message": "File validation failed",
                        "details": upload_serializer.errors
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            uploaded_file = upload_serializer.validated_data['file']
            
            # Save the uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mcap') as temp_file:
                for chunk in uploaded_file.chunks():
                    temp_file.write(chunk)
                temp_file_path = temp_file.name
            
            try:
                # Parse the MCAP file
                summary = self.parser_service.parse_mcap_file(temp_file_path)
                
                # Update the file path in the summary to show original filename
                summary.file_path = uploaded_file.name
                
                # Serialize the response
                response_serializer = McapSummarySerializer(summary)
                
                logger.info(f"Successfully parsed uploaded MCAP file: {uploaded_file.name}")
                return Response(response_serializer.data, status=status.HTTP_200_OK)
                
            finally:
                # Clean up temporary file
                try:
                    os.unlink(temp_file_path)
                except Exception as cleanup_error:
                    logger.warning(f"Failed to cleanup temporary file: {cleanup_error}")
            
        except McapParsingError as e:
            logger.error(f"MCAP parsing error: {str(e)}")
            return Response(
                {
                    "error": "Parsing failed",
                    "message": str(e),
                    "details": None
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Unexpected error processing uploaded MCAP file: {str(e)}")
            return Response(
                {
                    "error": "Internal server error",
                    "message": "An unexpected error occurred while processing the uploaded file",
                    "details": str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


@api_view(['GET'])
def health_check(request):
    """
    Simple health check endpoint for the MCAP API.
    
    Returns basic status information about the API service.
    """
    return Response(
        {
            "status": "healthy",
            "service": "MCAP Explorer API",
            "version": "1.0.0",
            "endpoints": {
                "parse": "/api/mcap/parse/",
                "channels": "/api/mcap/channels/",
                "validate": "/api/mcap/validate/",
                "health": "/api/health/"
            }
        },
        status=status.HTTP_200_OK
    )
