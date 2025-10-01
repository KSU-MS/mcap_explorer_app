"""
MCAP Parser Service

This service handles parsing MCAP files to extract metadata including:
- Time range information
- Channel information
- GPS data preview
- File statistics
"""

import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from mcap.reader import make_reader

# Set up debug logging
logging.basicConfig(level=logging.DEBUG)

logger = logging.getLogger(__name__)


@dataclass
class ChannelInfo:
    """Data class for channel information."""
    id: int
    topic: str
    message_encoding: str
    schema_name: Optional[str] = None
    message_count: int = 0
    frequency_hz: Optional[float] = None


@dataclass
class McapSummary:
    """Data class for MCAP file summary information."""
    file_path: str
    file_size_bytes: int
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    message_count: int
    channels: List[ChannelInfo]
    gps_preview: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, str]] = None


class McapParsingError(Exception):
    """Custom exception for MCAP parsing errors."""
    pass


class McapParserService:
    """
    Service class for parsing MCAP files and extracting metadata.
    
    This class follows modular design principles with clear separation of concerns
    for different parsing operations.
    """

    def __init__(self):
        """Initialize the MCAP parser service."""
        self.logger = logging.getLogger(__name__)

    def parse_mcap_file(self, file_path: str) -> McapSummary:
        """
        Parse an MCAP file and extract comprehensive summary information.
        
        Args:
            file_path: Path to the MCAP file to parse
            
        Returns:
            McapSummary object containing all extracted metadata
            
        Raises:
            McapParsingError: If file cannot be parsed or accessed
        """
        try:
            file_path_obj = Path(file_path)
            
            if not file_path_obj.exists():
                raise McapParsingError(f"MCAP file not found: {file_path}")
                
            if not file_path_obj.is_file():
                raise McapParsingError(f"Path is not a file: {file_path}")
                
            file_size = file_path_obj.stat().st_size
            
            with open(file_path, "rb") as f:
                reader = make_reader(f)
                summary = reader.get_summary()
                
                if not summary:
                    raise McapParsingError("Unable to read MCAP summary")
                
                # Extract time information
                start_time = self._nanoseconds_to_datetime(summary.statistics.message_start_time)
                end_time = self._nanoseconds_to_datetime(summary.statistics.message_end_time)
                duration = (summary.statistics.message_end_time - summary.statistics.message_start_time) / 1e9
                
                # Extract channel information
                channels = self._extract_channel_info(summary)
                
                # Extract metadata
                metadata = self._extract_metadata(summary)
                
                # Extract GPS preview (if available)
                gps_preview = self._extract_gps_preview(f, channels)
                
                return McapSummary(
                    file_path=str(file_path_obj.absolute()),
                    file_size_bytes=file_size,
                    start_time=start_time,
                    end_time=end_time,
                    duration_seconds=duration,
                    message_count=summary.statistics.message_count,
                    channels=channels,
                    gps_preview=gps_preview,
                    metadata=metadata
                )
                
        except Exception as e:
            self.logger.error(f"Error parsing MCAP file {file_path}: {str(e)}")
            if isinstance(e, McapParsingError):
                raise
            raise McapParsingError(f"Failed to parse MCAP file: {str(e)}")

    def _nanoseconds_to_datetime(self, nanoseconds: int) -> datetime:
        """
        Convert nanoseconds timestamp to datetime object.
        
        Args:
            nanoseconds: Timestamp in nanoseconds
            
        Returns:
            datetime object
        """
        return datetime.fromtimestamp(nanoseconds / 1e9)

    def _extract_channel_info(self, summary) -> List[ChannelInfo]:
        """
        Extract channel information from MCAP summary.
        
        Args:
            summary: MCAP summary object
            
        Returns:
            List of ChannelInfo objects
        """
        channels = []
        
        for channel_id, channel in summary.channels.items():
            # Calculate frequency if we have message count and duration
            frequency_hz = None
            if hasattr(summary, 'statistics') and summary.statistics.message_count > 0:
                duration_seconds = (summary.statistics.message_end_time - summary.statistics.message_start_time) / 1e9
                if duration_seconds > 0:
                    # This is approximate - we'd need per-channel message counts for accuracy
                    frequency_hz = summary.statistics.message_count / duration_seconds / len(summary.channels)
            
            channel_info = ChannelInfo(
                id=channel_id,
                topic=channel.topic,
                message_encoding=channel.message_encoding,
                schema_name=channel.schema_id if hasattr(channel, 'schema_id') else None,
                message_count=0,  # Would need to iterate messages to get accurate count
                frequency_hz=frequency_hz
            )
            channels.append(channel_info)
            
        return channels

    def _extract_metadata(self, summary) -> Dict[str, str]:
        """
        Extract metadata from MCAP summary.
        
        Args:
            summary: MCAP summary object
            
        Returns:
            Dictionary of metadata key-value pairs
        """
        metadata = {}
        
        if hasattr(summary, 'metadata'):
            for metadata_item in summary.metadata.values():
                if hasattr(metadata_item, 'metadata'):
                    metadata.update(metadata_item.metadata)
                    
        return metadata

    def _extract_gps_preview(self, file_handle, channels: List[ChannelInfo]) -> Optional[Dict[str, Any]]:
        """
        Extract GPS data preview from MCAP file.
        
        Args:
            file_handle: Open file handle for the MCAP file
            channels: List of channel information
            
        Returns:
            GPS preview data with coordinates or None if no GPS data found
        """
        try:
            # Look for GPS-related topics and their channel IDs
            gps_channels = []
            for channel in channels:
                topic_lower = channel.topic.lower()
                if any(gps_keyword in topic_lower for gps_keyword in ['gps', 'gnss', 'position', 'latitude', 'longitude']):
                    gps_channels.append({
                        'id': channel.id,
                        'topic': channel.topic,
                        'encoding': channel.message_encoding
                    })
            
            if not gps_channels:
                return None
            
            # Reset file handle to beginning and read raw messages
            file_handle.seek(0)
            reader = make_reader(file_handle)
            
            all_gps_coordinates = []
            message_count = 0
            
            # Check if we have separate latitude/longitude topics (like evelogger_vectornav)
            separate_coord_topics = self._has_separate_coordinate_topics(gps_channels)
            
            if separate_coord_topics:
                # Handle separate latitude and longitude topics
                self.logger.info(f"Detected separate coordinate topics, using combined extraction...")
                all_gps_coordinates = self._extract_combined_coordinates(reader, gps_channels)
            else:
                # First pass: collect ALL GPS coordinates from combined messages
                self.logger.info(f"Starting GPS coordinate extraction from {len(gps_channels)} GPS channels...")
            
            for schema, channel, message in reader.iter_messages():
                if channel.id in [ch['id'] for ch in gps_channels]:
                    try:
                        # Try to extract coordinates from raw message data
                        coords = self._extract_coordinates_from_raw_message(message.data, channel.topic, channel.message_encoding)
                        if coords:
                            # Add timestamp - MCAP messages have log_time and publish_time
                            timestamp = message.publish_time if hasattr(message, 'publish_time') and message.publish_time > 0 else message.log_time
                            coords['timestamp'] = self._nanoseconds_to_datetime(timestamp)
                            coords['timestamp_ns'] = timestamp  # Keep nanosecond timestamp for sorting
                            coords['channel_topic'] = channel.topic
                            
                            all_gps_coordinates.append(coords)
                            message_count += 1
                            
                            # Log progress every 1000 messages
                            if message_count % 1000 == 0:
                                self.logger.info(f"Extracted {message_count} GPS coordinates...")
                                
                    except Exception as msg_error:
                        self.logger.debug(f"Could not parse raw message from {channel.topic}: {msg_error}")
                        continue
            
            self.logger.info(f"Collected {len(all_gps_coordinates)} total GPS coordinates")
            
            # Debug: Print first few raw GPS coordinates for comparison
            if all_gps_coordinates:
                self.logger.info("=== RAW GPS COORDINATES DEBUG ===")
                for i, coord in enumerate(all_gps_coordinates[:5]):  # Print first 5 coordinates
                    self.logger.info(f"GPS Point {i+1}: lat={coord.get('latitude', 'N/A')}, lon={coord.get('longitude', 'N/A')}, topic={coord.get('channel_topic', 'N/A')}")
                self.logger.info("=== END GPS DEBUG ===")
            
            # Sort by timestamp to ensure chronological order
            all_gps_coordinates.sort(key=lambda x: x['timestamp_ns'])
            
            # Sample at 5Hz (every 200ms) for map display
            gps_coordinates = self._sample_gps_at_frequency(all_gps_coordinates, target_frequency_hz=5)
            
            if not gps_coordinates:
                # Still return channel info even if we couldn't extract coordinates
                return {
                    "available_gps_topics": [ch['topic'] for ch in gps_channels],
                    "coordinates": [],
                    "preview_note": f"Found {len(gps_channels)} GPS channel(s) but could not extract coordinates. This may be due to protobuf encoding without schema.",
                    "total_gps_messages": 0,
                    "channel_details": gps_channels,
                    "parsing_info": "GPS data detected but requires protobuf schema for full parsing"
                }
            
            # Calculate bounding box and statistics
            lats = [coord['latitude'] for coord in gps_coordinates if coord.get('latitude') is not None]
            lons = [coord['longitude'] for coord in gps_coordinates if coord.get('longitude') is not None]
            
            gps_preview = {
                "available_gps_topics": [ch['topic'] for ch in gps_channels],
                "coordinates": gps_coordinates,
                "total_gps_messages": len(all_gps_coordinates),
                "sampled_gps_messages": len(gps_coordinates),
                "sampling_note": f"Sampled {len(gps_coordinates)} coordinates from {len(all_gps_coordinates)} total GPS points at 5Hz for map display",
                "sampling_frequency_hz": 5.0
            }
            
            if lats and lons:
                gps_preview.update({
                    "bounding_box": {
                        "north": max(lats),
                        "south": min(lats),
                        "east": max(lons),
                        "west": min(lons),
                        "center_lat": sum(lats) / len(lats),
                        "center_lon": sum(lons) / len(lons)
                    }
                })
            
            return gps_preview
            
        except Exception as e:
            self.logger.warning(f"Could not extract GPS preview: {str(e)}")
            return None
    
    def _extract_coordinates_from_raw_message(self, raw_data: bytes, topic: str, encoding: str) -> Optional[Dict[str, Any]]:
        """
        Extract latitude and longitude from raw message data.
        
        Args:
            raw_data: Raw message bytes
            topic: Topic name for context
            encoding: Message encoding (e.g., 'protobuf')
            
        Returns:
            Dictionary with lat/lon coordinates or None
        """
        try:
            if encoding.lower() == 'protobuf':
                # Try multiple parsing approaches for protobuf messages
                coords = self._parse_protobuf_gps_fields_improved(raw_data, topic)
                if coords:
                    return coords
            
            # If we can't parse protobuf, return basic info
            return None
            
        except Exception as e:
            self.logger.debug(f"Error extracting coordinates from raw data: {e}")
            return None
    
    def _parse_protobuf_gps_fields_improved(self, raw_data: bytes, topic: str) -> Optional[Dict[str, Any]]:
        """
        Improved GPS coordinate extraction from protobuf bytes.
        
        This method uses multiple strategies to extract GPS coordinates:
        1. Try to decode as protobuf with common GPS message schemas
        2. Use topic-specific parsing for known formats (evelogger, vectornav)
        3. Fall back to intelligent binary scanning with better validation
        """
        try:
            coords = {}
            
            # Strategy 1: Try to decode as protobuf message if possible
            try:
                decoded_coords = self._try_protobuf_decoding(raw_data, topic)
                if decoded_coords:
                    return decoded_coords
            except Exception as e:
                self.logger.debug(f"Protobuf decoding failed: {e}")
            
            # Strategy 2: Topic-specific parsing for known formats
            if 'evelogger' in topic.lower() or 'vectornav' in topic.lower():
                coords = self._parse_evelogger_vectornav_message(raw_data, topic)
                if coords:
                    return coords
            
            # Strategy 3: Improved binary scanning with better validation
            coords = self._parse_gps_binary_scan(raw_data, topic)
            if coords:
                return coords
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error parsing protobuf GPS fields: {e}")
            return None
    
    def _try_protobuf_decoding(self, raw_data: bytes, topic: str) -> Optional[Dict[str, Any]]:
        """
        Try to decode protobuf message using common GPS message schemas.
        """
        try:
            # This would require protobuf schema definitions
            # For now, return None to fall back to other methods
            return None
        except Exception:
            return None
    
    def _parse_evelogger_vectornav_message(self, raw_data: bytes, topic: str) -> Optional[Dict[str, Any]]:
        """
        Parse evelogger/vectornav specific GPS messages.
        
        Based on the topic names like 'evelogger_vectornav_latitude' and 'evelogger_vectornav_longitude',
        these appear to be individual coordinate messages rather than combined GPS messages.
        """
        try:
            import struct
            
            coords = {}
            
            # For evelogger/vectornav, the messages might be individual coordinate values
            # Try to parse as single float/double values
            
            if len(raw_data) >= 4:
                # Try as 32-bit float
                try:
                    value = struct.unpack('<f', raw_data[:4])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        if 'latitude' in topic.lower():
                            coords['latitude'] = float(value)
                        elif 'longitude' in topic.lower():
                            coords['longitude'] = float(value)
                        return coords
                except struct.error:
                    pass
            
            if len(raw_data) >= 8:
                # Try as 64-bit double
                try:
                    value = struct.unpack('<d', raw_data[:8])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        if 'latitude' in topic.lower():
                            coords['latitude'] = float(value)
                        elif 'longitude' in topic.lower():
                            coords['longitude'] = float(value)
                        return coords
                except struct.error:
                    pass
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error parsing evelogger/vectornav message: {e}")
            return None
    
    def _parse_gps_binary_scan(self, raw_data: bytes, topic: str) -> Optional[Dict[str, Any]]:
        """
        Improved binary scanning for GPS coordinates with better validation.
        """
        try:
            import struct
            
            coords = {}
            candidate_values = []
            
            # Collect all valid-looking coordinate values
            for offset in range(0, len(raw_data) - 3, 1):
                try:
                    # Try 32-bit float
                    value = struct.unpack('<f', raw_data[offset:offset+4])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        candidate_values.append(('float', value, offset))
                except struct.error:
                    pass
            
                for offset in range(0, len(raw_data) - 7, 1):
                    try:
                        # Try 64-bit double
                        value = struct.unpack('<d', raw_data[offset:offset+8])[0]
                        if self._is_valid_gps_coordinate(value, topic):
                            candidate_values.append(('double', value, offset))
                    except struct.error:
                        pass
            
            # Sort candidates by offset (earlier in message is more likely to be correct)
            candidate_values.sort(key=lambda x: x[2])
            
            # Select the first valid latitude and longitude
            for data_type, value, offset in candidate_values:
                        if -90 <= value <= 90 and abs(value) > 0.001:
                            if 'latitude' not in coords:
                                coords['latitude'] = float(value)
                        elif -180 <= value <= 180 and abs(value) > 0.001:
                            if 'longitude' not in coords:
                                coords['longitude'] = float(value)
                        
                        if 'latitude' in coords and 'longitude' in coords:
                            break
            
            # Return coordinates if we found both
            if 'latitude' in coords and 'longitude' in coords:
                    return coords
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error in binary GPS scan: {e}")
            return None
    
    def _is_valid_gps_coordinate(self, value: float, topic: str) -> bool:
        """
        Validate if a value looks like a valid GPS coordinate.
        """
        try:
            # Check for NaN or infinity
            if not (value == value) or value == float('inf') or value == float('-inf'):
                return False
            
            # Basic range checks
            if 'latitude' in topic.lower():
                return -90 <= value <= 90 and abs(value) > 0.001
            elif 'longitude' in topic.lower():
                return -180 <= value <= 180 and abs(value) > 0.001
            else:
                # General GPS coordinate check
                return ((-90 <= value <= 90 and abs(value) > 0.001) or 
                        (-180 <= value <= 180 and abs(value) > 0.001))
        except Exception:
            return False
    
    def _has_separate_coordinate_topics(self, gps_channels: List[Dict[str, Any]]) -> bool:
        """
        Check if GPS channels contain separate latitude and longitude topics.
        """
        topics = [ch['topic'].lower() for ch in gps_channels]
        
        # Check for patterns like 'latitude' and 'longitude' in separate topics
        has_latitude_topic = any('latitude' in topic for topic in topics)
        has_longitude_topic = any('longitude' in topic for topic in topics)
        
        # Also check for evelogger/vectornav patterns
        has_evelogger_lat = any('evelogger' in topic and 'latitude' in topic for topic in topics)
        has_evelogger_lon = any('evelogger' in topic and 'longitude' in topic for topic in topics)
        
        return (has_latitude_topic and has_longitude_topic) or (has_evelogger_lat and has_evelogger_lon)
    
    def _extract_combined_coordinates(self, reader, gps_channels: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract GPS coordinates from separate latitude and longitude topics.
        """
        try:
            # Collect individual coordinate messages
            lat_messages = []  # (timestamp_ns, value, topic)
            lon_messages = []  # (timestamp_ns, value, topic)
            
            for schema, channel, message in reader.iter_messages():
                if channel.id in [ch['id'] for ch in gps_channels]:
                    try:
                        # Extract single coordinate from message
                        coord_value = self._extract_single_coordinate(message.data, channel.topic, channel.message_encoding)
                        if coord_value is not None:
                            timestamp = message.publish_time if hasattr(message, 'publish_time') and message.publish_time > 0 else message.log_time
                            
                            # Debug: Log individual coordinate extraction
                            if len(lat_messages) + len(lon_messages) < 10:  # Only log first 10 for debugging
                                self.logger.info(f"Extracted {channel.topic}: {coord_value}")
                            
                            if 'latitude' in channel.topic.lower():
                                lat_messages.append((timestamp, coord_value, channel.topic))
                            elif 'longitude' in channel.topic.lower():
                                lon_messages.append((timestamp, coord_value, channel.topic))
                                
                    except Exception as msg_error:
                        self.logger.debug(f"Could not parse coordinate from {channel.topic}: {msg_error}")
                        continue
            
            # Sort by timestamp
            lat_messages.sort(key=lambda x: x[0])
            lon_messages.sort(key=lambda x: x[0])
            
            # Combine latitude and longitude messages by timestamp proximity
            combined_coordinates = []
            
            # Create a time window for matching (e.g., 100ms)
            time_window_ns = int(0.1 * 1e9)  # 100ms in nanoseconds
            
            lat_idx = 0
            lon_idx = 0
            
            while lat_idx < len(lat_messages) and lon_idx < len(lon_messages):
                lat_time, lat_value, lat_topic = lat_messages[lat_idx]
                lon_time, lon_value, lon_topic = lon_messages[lon_idx]
                
                # Check if timestamps are close enough to be considered the same GPS reading
                time_diff = abs(lat_time - lon_time)
                
                if time_diff <= time_window_ns:
                    # Combine the coordinates
                    combined_coordinates.append({
                        'latitude': lat_value,
                        'longitude': lon_value,
                        'timestamp': self._nanoseconds_to_datetime(lat_time),
                        'timestamp_ns': lat_time,
                        'channel_topic': f"{lat_topic}+{lon_topic}",
                        'time_diff_ms': time_diff / 1e6  # Time difference in milliseconds
                    })
                    lat_idx += 1
                    lon_idx += 1
                elif lat_time < lon_time:
                    # Latitude message is earlier, advance latitude
                    lat_idx += 1
                else:
                    # Longitude message is earlier, advance longitude
                    lon_idx += 1
            
            self.logger.info(f"Combined {len(combined_coordinates)} GPS coordinates from separate topics")
            
            # Debug: Print first few combined GPS coordinates for comparison
            if combined_coordinates:
                self.logger.info("=== COMBINED GPS COORDINATES DEBUG ===")
                for i, coord in enumerate(combined_coordinates[:5]):  # Print first 5 coordinates
                    self.logger.info(f"Combined GPS Point {i+1}: lat={coord.get('latitude', 'N/A')}, lon={coord.get('longitude', 'N/A')}, topic={coord.get('channel_topic', 'N/A')}, time_diff_ms={coord.get('time_diff_ms', 'N/A')}")
                self.logger.info("=== END COMBINED GPS DEBUG ===")
            
            return combined_coordinates
            
        except Exception as e:
            self.logger.error(f"Error extracting combined coordinates: {e}")
            return []
    
    def _extract_single_coordinate(self, raw_data: bytes, topic: str, encoding: str) -> Optional[float]:
        """
        Extract a single coordinate value (latitude or longitude) from raw message data.
        """
        try:
            if encoding.lower() == 'protobuf':
                # Try to parse as single coordinate value
                if 'evelogger' in topic.lower() or 'vectornav' in topic.lower():
                    return self._parse_single_evelogger_coordinate(raw_data, topic)
                else:
                    return self._parse_single_coordinate_generic(raw_data, topic)
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error extracting single coordinate: {e}")
            return None
    
    def _parse_single_evelogger_coordinate(self, raw_data: bytes, topic: str) -> Optional[float]:
        """
        Parse single coordinate from evelogger/vectornav message.
        """
        try:
            import struct
            
            if len(raw_data) >= 4:
                # Try as 32-bit float
                try:
                    value = struct.unpack('<f', raw_data[:4])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        return float(value)
                except struct.error:
                    pass
            
            if len(raw_data) >= 8:
                # Try as 64-bit double
                try:
                    value = struct.unpack('<d', raw_data[:8])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        return float(value)
                except struct.error:
                    pass
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error parsing evelogger coordinate: {e}")
            return None
    
    def _parse_single_coordinate_generic(self, raw_data: bytes, topic: str) -> Optional[float]:
        """
        Generic parsing for single coordinate values.
        """
        try:
            import struct
            
            # Try to find the first valid coordinate value
            for offset in range(0, len(raw_data) - 3, 1):
                try:
                    value = struct.unpack('<f', raw_data[offset:offset+4])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        return float(value)
                except struct.error:
                    pass
            
            for offset in range(0, len(raw_data) - 7, 1):
                try:
                    value = struct.unpack('<d', raw_data[offset:offset+8])[0]
                    if self._is_valid_gps_coordinate(value, topic):
                        return float(value)
                except struct.error:
                    pass
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error parsing generic coordinate: {e}")
            return None
    
    def _sample_gps_at_frequency(self, coordinates: List[Dict[str, Any]], target_frequency_hz: float = 5.0) -> List[Dict[str, Any]]:
        """
        Sample GPS coordinates at a target frequency to reduce data volume.
        
        Args:
            coordinates: List of GPS coordinates sorted by timestamp
            target_frequency_hz: Target sampling frequency (default 5Hz = every 200ms)
            
        Returns:
            List of sampled GPS coordinates
        """
        if not coordinates:
            return []
        
        if len(coordinates) <= 1:
            return coordinates
        
        # Calculate interval in nanoseconds
        interval_ns = int(1e9 / target_frequency_hz)  # 200ms = 200,000,000 nanoseconds for 5Hz
        
        sampled_coordinates = []
        last_timestamp = None
        
        for coord in coordinates:
            current_timestamp = coord['timestamp_ns']
            
            # Always include the first coordinate
            if last_timestamp is None:
                sampled_coordinates.append(coord)
                last_timestamp = current_timestamp
            # Include coordinate if enough time has passed
            elif current_timestamp - last_timestamp >= interval_ns:
                sampled_coordinates.append(coord)
                last_timestamp = current_timestamp
        
        # Always include the last coordinate to complete the route
        if coordinates and sampled_coordinates and coordinates[-1]['timestamp_ns'] != sampled_coordinates[-1]['timestamp_ns']:
            sampled_coordinates.append(coordinates[-1])
        
        self.logger.info(f"Sampled GPS coordinates: {len(coordinates)} -> {len(sampled_coordinates)} (target: {target_frequency_hz}Hz)")
        
        return sampled_coordinates
    
    def _extract_coordinates_from_message(self, proto_message, topic: str) -> Optional[Dict[str, Any]]:
        """
        Extract latitude and longitude from a GPS message.
        
        Args:
            proto_message: Decoded protobuf message
            topic: Topic name for context
            
        Returns:
            Dictionary with lat/lon coordinates or None
        """
        try:
            coords = {}
            
            # Handle different message types and field names
            if hasattr(proto_message, 'latitude') and hasattr(proto_message, 'longitude'):
                coords['latitude'] = float(proto_message.latitude)
                coords['longitude'] = float(proto_message.longitude)
            elif hasattr(proto_message, 'lat') and hasattr(proto_message, 'lon'):
                coords['latitude'] = float(proto_message.lat)
                coords['longitude'] = float(proto_message.lon)
            elif hasattr(proto_message, 'position'):
                pos = proto_message.position
                if hasattr(pos, 'latitude') and hasattr(pos, 'longitude'):
                    coords['latitude'] = float(pos.latitude)
                    coords['longitude'] = float(pos.longitude)
            
            # Try to extract additional GPS data
            if hasattr(proto_message, 'altitude'):
                coords['altitude'] = float(proto_message.altitude)
            elif hasattr(proto_message, 'alt'):
                coords['altitude'] = float(proto_message.alt)
                
            if hasattr(proto_message, 'heading'):
                coords['heading'] = float(proto_message.heading)
            elif hasattr(proto_message, 'yaw'):
                coords['heading'] = float(proto_message.yaw)
                
            if hasattr(proto_message, 'speed'):
                coords['speed'] = float(proto_message.speed)
            elif hasattr(proto_message, 'velocity'):
                if hasattr(proto_message.velocity, 'linear'):
                    vel = proto_message.velocity.linear
                    if hasattr(vel, 'x') and hasattr(vel, 'y'):
                        coords['speed'] = (vel.x ** 2 + vel.y ** 2) ** 0.5
            
            # Check if we have valid coordinates
            if 'latitude' in coords and 'longitude' in coords:
                # Basic validation for reasonable GPS coordinates
                if (-90 <= coords['latitude'] <= 90 and -180 <= coords['longitude'] <= 180):
                    return coords
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Error extracting coordinates: {e}")
            return None

    def get_channel_summary(self, file_path: str) -> List[Dict[str, Any]]:
        """
        Get a quick summary of channels in an MCAP file.
        
        Args:
            file_path: Path to the MCAP file
            
        Returns:
            List of channel summary dictionaries
        """
        try:
            summary = self.parse_mcap_file(file_path)
            return [
                {
                    "id": channel.id,
                    "topic": channel.topic,
                    "message_encoding": channel.message_encoding,
                    "schema_name": channel.schema_name,
                    "estimated_frequency_hz": channel.frequency_hz
                }
                for channel in summary.channels
            ]
        except Exception as e:
            self.logger.error(f"Error getting channel summary for {file_path}: {str(e)}")
            raise McapParsingError(f"Failed to get channel summary: {str(e)}")

    def validate_mcap_file(self, file_path: str) -> bool:
        """
        Validate if a file is a valid MCAP file.
        
        Args:
            file_path: Path to the file to validate
            
        Returns:
            True if valid MCAP file, False otherwise
        """
        try:
            with open(file_path, "rb") as f:
                reader = make_reader(f)
                summary = reader.get_summary()
                return summary is not None
        except Exception:
            return False