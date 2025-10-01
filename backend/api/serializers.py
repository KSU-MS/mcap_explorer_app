"""
Serializers for MCAP Explorer API

This module contains Django REST Framework serializers for handling
MCAP file data serialization and validation.
"""

from rest_framework import serializers
from datetime import datetime
from typing import Dict, Any, List


class ChannelInfoSerializer(serializers.Serializer):
    """Serializer for MCAP channel information."""
    
    id = serializers.IntegerField(read_only=True)
    topic = serializers.CharField(read_only=True)
    message_encoding = serializers.CharField(read_only=True)
    schema_name = serializers.CharField(read_only=True, allow_null=True)
    message_count = serializers.IntegerField(read_only=True)
    frequency_hz = serializers.FloatField(read_only=True, allow_null=True)


class McapSummarySerializer(serializers.Serializer):
    """Serializer for MCAP file summary information."""
    
    file_path = serializers.CharField(read_only=True)
    file_size_bytes = serializers.IntegerField(read_only=True)
    start_time = serializers.DateTimeField(read_only=True)
    end_time = serializers.DateTimeField(read_only=True)
    duration_seconds = serializers.FloatField(read_only=True)
    message_count = serializers.IntegerField(read_only=True)
    channels = ChannelInfoSerializer(many=True, read_only=True)
    gps_preview = serializers.DictField(read_only=True, allow_null=True)
    metadata = serializers.DictField(read_only=True, allow_null=True)


class McapParseRequestSerializer(serializers.Serializer):
    """Serializer for MCAP file parse request."""
    
    file_path = serializers.CharField(
        max_length=500,
        help_text="Path to the MCAP file to parse"
    )
    
    def validate_file_path(self, value):
        """Validate that the file path is provided and not empty."""
        if not value or not value.strip():
            raise serializers.ValidationError("File path cannot be empty")
        return value.strip()


class McapValidationSerializer(serializers.Serializer):
    """Serializer for MCAP file validation response."""
    
    file_path = serializers.CharField(read_only=True)
    is_valid = serializers.BooleanField(read_only=True)
    error_message = serializers.CharField(read_only=True, allow_null=True)


class ChannelSummarySerializer(serializers.Serializer):
    """Serializer for quick channel summary information."""
    
    id = serializers.IntegerField(read_only=True)
    topic = serializers.CharField(read_only=True)
    message_encoding = serializers.CharField(read_only=True)
    schema_name = serializers.CharField(read_only=True, allow_null=True)
    estimated_frequency_hz = serializers.FloatField(read_only=True, allow_null=True)


class McapFileUploadSerializer(serializers.Serializer):
    """Serializer for MCAP file upload."""
    
    file = serializers.FileField(
        help_text="MCAP file to upload and parse"
    )
    
    def validate_file(self, value):
        """Validate the uploaded file."""
        if not value:
            raise serializers.ValidationError("File is required")
            
        # Check file extension
        if not value.name.lower().endswith('.mcap'):
            raise serializers.ValidationError("File must have .mcap extension")
            
        # Check file size (500MB limit)
        max_size = 500 * 1024 * 1024  # 500MB
        if value.size > max_size:
            raise serializers.ValidationError(f"File size cannot exceed {max_size / (1024*1024)}MB")
            
        return value


class ErrorResponseSerializer(serializers.Serializer):
    """Serializer for error responses."""
    
    error = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)
    details = serializers.CharField(read_only=True, allow_null=True)
