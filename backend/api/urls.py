"""
URL Configuration for MCAP Explorer API

This module defines the URL patterns for MCAP file processing endpoints.
"""

from django.urls import path
from .views import (
    McapParserAPIView,
    McapChannelsAPIView,
    McapValidationAPIView,
    McapFileUploadAPIView,
    health_check
)

app_name = 'api'

urlpatterns = [
    # Health check endpoint
    path('health/', health_check, name='health-check'),
    
    # MCAP processing endpoints
    path('mcap/parse/', McapParserAPIView.as_view(), name='mcap-parse'),
    path('mcap/channels/', McapChannelsAPIView.as_view(), name='mcap-channels'),
    path('mcap/validate/', McapValidationAPIView.as_view(), name='mcap-validate'),
    path('mcap/upload/', McapFileUploadAPIView.as_view(), name='mcap-upload'),
]