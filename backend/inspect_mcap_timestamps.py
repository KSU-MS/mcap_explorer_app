#!/usr/bin/env python3
"""
Script to inspect timestamp information available in MCAP messages.
This helps understand what timing data is available for GPS coordinates.
"""

import sys
from pathlib import Path
from mcap.reader import make_reader
from datetime import datetime

def nanoseconds_to_datetime(nanoseconds):
    """Convert nanoseconds timestamp to datetime object."""
    return datetime.fromtimestamp(nanoseconds / 1e9)

def inspect_mcap_timestamps(file_path):
    """Inspect timestamp information in an MCAP file."""
    try:
        with open(file_path, "rb") as f:
            reader = make_reader(f)
            
            print(f"Inspecting MCAP file: {file_path}")
            print("=" * 60)
            
            # Get summary info
            summary = reader.get_summary()
            if summary:
                print(f"File duration: {(summary.statistics.message_end_time - summary.statistics.message_start_time) / 1e9:.2f} seconds")
                print(f"Start time: {nanoseconds_to_datetime(summary.statistics.message_start_time)}")
                print(f"End time: {nanoseconds_to_datetime(summary.statistics.message_end_time)}")
                print(f"Total messages: {summary.statistics.message_count}")
                print()
            
            # Look for GPS channels
            gps_channels = []
            if summary:
                for channel_id, channel in summary.channels.items():
                    topic_lower = channel.topic.lower()
                    if any(gps_keyword in topic_lower for gps_keyword in ['gps', 'gnss', 'position', 'latitude', 'longitude']):
                        gps_channels.append((channel_id, channel.topic))
                        print(f"Found GPS channel: {channel_id} -> {channel.topic}")
            
            if not gps_channels:
                print("No GPS channels found")
                return
            
            print(f"\nInspecting first 5 GPS messages...")
            print("-" * 60)
            
            # Reset and read messages
            f.seek(0)
            reader = make_reader(f)
            
            message_count = 0
            for schema, channel, message in reader.iter_messages():
                if channel.id in [ch_id for ch_id, _ in gps_channels] and message_count < 5:
                    print(f"\nMessage {message_count + 1} from channel {channel.id} ({channel.topic}):")
                    
                    # Show all timestamp-related attributes
                    print(f"  All message attributes: {[attr for attr in dir(message) if not attr.startswith('_')]}")
                    
                    # Show specific timestamp fields
                    print(f"  log_time: {message.log_time} -> {nanoseconds_to_datetime(message.log_time)}")
                    
                    if hasattr(message, 'publish_time'):
                        print(f"  publish_time: {message.publish_time} -> {nanoseconds_to_datetime(message.publish_time) if message.publish_time > 0 else 'Not set'}")
                    
                    # Show sequence if available
                    if hasattr(message, 'sequence'):
                        print(f"  sequence: {message.sequence}")
                    
                    # Show raw data size
                    print(f"  data size: {len(message.data)} bytes")
                    
                    message_count += 1
                    
                if message_count >= 5:
                    break
            
            print(f"\nInspected {message_count} GPS messages")
            
    except Exception as e:
        print(f"Error inspecting MCAP file: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python inspect_mcap_timestamps.py <mcap_file>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    if not Path(file_path).exists():
        print(f"File not found: {file_path}")
        sys.exit(1)
    
    inspect_mcap_timestamps(file_path)