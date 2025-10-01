'use client';

import { useState } from 'react';
import Link from 'next/link';
import dynamic from 'next/dynamic';

// Dynamic import to avoid SSR issues with Leaflet
const GpsMap = dynamic(() => import('../../components/GpsMap'), { 
  ssr: false,
  loading: () => <div className="bg-gray-100 border rounded-lg p-8 text-center">Loading map...</div>
});
export default function UploadPage() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];
    if (selectedFile) {
      // Validate file type
      if (!selectedFile.name.toLowerCase().endsWith('.mcap')) {
        setError('Please select an MCAP file (.mcap extension required)');
        setFile(null);
        return;
      }
      
      // Check file size (500MB limit)
      const maxSize = 500 * 1024 * 1024; // 500MB
      if (selectedFile.size > maxSize) {
        setError('File size cannot exceed 500MB');
        setFile(null);
        return;
      }
      
      setFile(selectedFile);
      setError(null);
      setResult(null);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file first');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch('http://localhost:8000/api/mcap/upload/', {
        method: 'POST',
        body: formData,
      });

      const data = await response.json();

      if (response.ok) {
        setResult(data);
      } else {
        setError(data.message || 'Failed to process file');
      }
    } catch (err) {
      setError('Network error: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const formatFileSize = (bytes) => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const formatDuration = (seconds) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const remainingSeconds = (seconds % 60).toFixed(2);
    
    if (hours > 0) {
      return `${hours}h ${minutes}m ${remainingSeconds}s`;
    } else if (minutes > 0) {
      return `${minutes}m ${remainingSeconds}s`;
    } else {
      return `${remainingSeconds}s`;
    }
  };

  const calculateDistance = (lat1, lon1, lat2, lon2) => {
    // Haversine formula to calculate distance between two points on Earth
    const R = 6371; // Earth's radius in kilometers
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = 
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
      Math.sin(dLon / 2) * Math.sin(dLon / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    const distance = R * c; // Distance in kilometers
    return distance;
  };

  return (
    <div className="min-h-screen bg-gray-50 py-8">
      <div className="max-w-4xl mx-auto px-4">
        <div className="bg-white rounded-lg shadow-md p-6">
          <h1 className="text-3xl font-bold text-gray-900 mb-8">
            MCAP Explorer - File Upload
          </h1>

          {/* File Upload Section */}
          <div className="mb-8">
            <label className="block text-sm font-medium text-gray-700 mb-4">
              Select MCAP File
            </label>
            <div className="flex items-center space-x-4">
              <input
                type="file"
                accept=".mcap"
                onChange={handleFileChange}
                className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
              />
              <button
                onClick={handleUpload}
                disabled={!file || loading}
                className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
              >
                {loading ? 'Processing...' : 'Upload & Parse'}
              </button>
            </div>
            
            {file && (
              <div className="mt-4 text-sm text-gray-600">
                <p>Selected: {file.name}</p>
                <p>Size: {formatFileSize(file.size)}</p>
              </div>
            )}
          </div>

          {/* Error Display */}
          {error && (
            <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg">
              <div className="flex">
                <div className="ml-3">
                  <h3 className="text-sm font-medium text-red-800">Error</h3>
                  <div className="mt-2 text-sm text-red-700">
                    <p>{error}</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Loading State */}
          {loading && (
            <div className="flex justify-center items-center py-8">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
              <span className="ml-3 text-lg text-gray-600">Processing MCAP file...</span>
            </div>
          )}

          {/* Results Display */}
          {result && (
            <div className="space-y-6">
              <h2 className="text-2xl font-semibold text-gray-900">Analysis Results</h2>
              
              {/* File Information */}
              <div className="bg-gray-50 p-4 rounded-lg">
                <h3 className="text-lg font-medium text-gray-900 mb-3">File Information</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="font-medium">File Name:</span> {result.file_path}
                  </div>
                  <div>
                    <span className="font-medium">File Size:</span> {formatFileSize(result.file_size_bytes)}
                  </div>
                  <div>
                    <span className="font-medium">Duration:</span> {formatDuration(result.duration_seconds)}
                  </div>
                  <div>
                    <span className="font-medium">Message Count:</span> {result.message_count.toLocaleString()}
                  </div>
                </div>
              </div>

              {/* Time Range */}
              <div className="bg-gray-50 p-4 rounded-lg">
                <h3 className="text-lg font-medium text-gray-900 mb-3">Time Range</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="font-medium">Start Time:</span><br />
                    <span className="text-gray-600">{new Date(result.start_time).toLocaleString()}</span>
                  </div>
                  <div>
                    <span className="font-medium">End Time:</span><br />
                    <span className="text-gray-600">{new Date(result.end_time).toLocaleString()}</span>
                  </div>
                </div>
              </div>

              {/* Channels Information */}
              <div className="bg-gray-50 p-4 rounded-lg">
                <h3 className="text-lg font-medium text-gray-900 mb-3">
                  Channels ({result.channels.length})
                </h3>
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-100">
                      <tr>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          ID
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Topic
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Encoding
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Schema
                        </th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Frequency (Hz)
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      {result.channels.map((channel) => (
                        <tr key={channel.id}>
                          <td className="px-4 py-2 text-sm text-gray-900">{channel.id}</td>
                          <td className="px-4 py-2 text-sm text-gray-900 font-mono text-xs">
                            {channel.topic}
                          </td>
                          <td className="px-4 py-2 text-sm text-gray-600">{channel.message_encoding}</td>
                          <td className="px-4 py-2 text-sm text-gray-600">
                            {channel.schema_name || 'N/A'}
                          </td>
                          <td className="px-4 py-2 text-sm text-gray-600">
                            {channel.frequency_hz ? channel.frequency_hz.toFixed(2) : 'N/A'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* GPS Preview */}
              {result.gps_preview && (
                <div className="bg-gray-50 p-4 rounded-lg">
                  <h3 className="text-lg font-medium text-gray-900 mb-3">
                    GPS Route Information
                    {result.gps_preview.total_gps_messages !== undefined && (
                      <span className="text-sm font-normal text-gray-600">
                        {result.gps_preview.sampled_gps_messages && result.gps_preview.total_gps_messages ? 
                          <> ({result.gps_preview.sampled_gps_messages} sampled / {result.gps_preview.total_gps_messages} total)</> :
                          <> ({result.gps_preview.total_gps_messages} coordinates)</>}
                      </span>
                    )}
                  </h3>
                  
                  {/* GPS Topics */}
                  {result.gps_preview.available_gps_topics && (
                    <div className="mb-4">
                      <span className="font-medium text-gray-700">Available GPS Topics:</span>
                      <div className="flex flex-wrap gap-2 mt-2">
                        {result.gps_preview.available_gps_topics.map((topic, index) => (
                          <span key={index} className="px-2 py-1 bg-blue-100 text-blue-800 text-xs font-mono rounded">
                            {topic}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Bounding Box Info */}
                  {result.gps_preview.bounding_box && (
                    <div className="mb-4 p-3 bg-white rounded border">
                      <h4 className="font-medium text-gray-900 mb-2">Route Coverage</h4>
                      <div className="grid grid-cols-2 md:grid-cols-3 gap-3 text-sm">
                        <div>
                          <span className="font-medium text-gray-600">Center:</span><br/>
                          <span className="font-mono text-xs text-gray-800">
                            {result.gps_preview.bounding_box.center_lat.toFixed(6)}, {result.gps_preview.bounding_box.center_lon.toFixed(6)}
                          </span>
                        </div>
                        <div>
                          <span className="font-medium text-gray-600">North:</span><br/>
                          <span className="font-mono text-xs text-gray-800">
                            {result.gps_preview.bounding_box.north.toFixed(6)}
                          </span>
                        </div>
                        <div>
                          <span className="font-medium text-gray-600">South:</span><br/>
                          <span className="font-mono text-xs text-gray-800">
                            {result.gps_preview.bounding_box.south.toFixed(6)}
                          </span>
                        </div>
                        <div>
                          <span className="font-medium text-gray-600">East:</span><br/>
                          <span className="font-mono text-xs text-gray-800">
                            {result.gps_preview.bounding_box.east.toFixed(6)}
                          </span>
                        </div>
                        <div>
                          <span className="font-medium text-gray-600">West:</span><br/>
                          <span className="font-mono text-xs text-gray-800">
                            {result.gps_preview.bounding_box.west.toFixed(6)}
                          </span>
                        </div>
                        <div>
                          <span className="font-medium text-gray-600">Distance:</span><br/>
                          <span className="font-mono text-xs text-gray-800">
                            ~{calculateDistance(
                              result.gps_preview.bounding_box.north,
                              result.gps_preview.bounding_box.west,
                              result.gps_preview.bounding_box.south,
                              result.gps_preview.bounding_box.east
                            ).toFixed(2)} km
                          </span>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Interactive GPS Map */}
                  {result.gps_preview.coordinates && result.gps_preview.coordinates.length > 0 && (
                    <div className="mb-4">
                      <h4 className="font-medium text-gray-900 mb-2">Interactive Route Map</h4>
                      <div className="bg-white border rounded">
                        <GpsMap 
                          coordinates={result.gps_preview.coordinates}
                          boundingBox={result.gps_preview.bounding_box}
                        />
                        <div className="p-3 bg-gray-50 border-t text-xs text-gray-600">
                          📊 Showing {result.gps_preview.sampled_gps_messages || result.gps_preview.coordinates.length} points
                          {result.gps_preview.total_gps_messages && result.gps_preview.sampled_gps_messages && (
                            <> sampled from {result.gps_preview.total_gps_messages} total GPS coordinates</>
                          )}
                          {result.gps_preview.sampling_frequency_hz && (
                            <> at {result.gps_preview.sampling_frequency_hz}Hz</>
                          )}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Sample GPS Coordinates */}
                  {result.gps_preview.coordinates && result.gps_preview.coordinates.length > 0 && (
                    <div className="mb-4">
                      <h4 className="font-medium text-gray-900 mb-2">Sample GPS Coordinates</h4>
                      <div className="bg-white border rounded overflow-hidden">
                        <div className="max-h-60 overflow-y-auto">
                          <table className="min-w-full text-xs">
                            <thead className="bg-gray-100 sticky top-0">
                              <tr>
                                <th className="px-2 py-1 text-left font-medium text-gray-500">Time</th>
                                <th className="px-2 py-1 text-left font-medium text-gray-500">Latitude</th>
                                <th className="px-2 py-1 text-left font-medium text-gray-500">Longitude</th>
                                <th className="px-2 py-1 text-left font-medium text-gray-500">Altitude</th>
                                <th className="px-2 py-1 text-left font-medium text-gray-500">Speed</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-gray-200">
                              {result.gps_preview.coordinates.slice(0, 10).map((coord, index) => (
                                <tr key={index} className="hover:bg-gray-50">
                                  <td className="px-2 py-1 font-mono text-gray-600">
                                    {new Date(coord.timestamp).toLocaleTimeString()}
                                  </td>
                                  <td className="px-2 py-1 font-mono text-gray-900">
                                    {coord.latitude.toFixed(6)}
                                  </td>
                                  <td className="px-2 py-1 font-mono text-gray-900">
                                    {coord.longitude.toFixed(6)}
                                  </td>
                                  <td className="px-2 py-1 font-mono text-gray-600">
                                    {coord.altitude ? coord.altitude.toFixed(1) + 'm' : 'N/A'}
                                  </td>
                                  <td className="px-2 py-1 font-mono text-gray-600">
                                    {coord.speed ? coord.speed.toFixed(1) + ' m/s' : 'N/A'}
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                        {result.gps_preview.coordinates.length > 10 && (
                          <div className="px-2 py-1 text-xs text-gray-500 bg-gray-50 text-center">
                            Showing first 10 of {result.gps_preview.coordinates.length} coordinates
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Google Maps Link */}
                  {result.gps_preview.bounding_box && (
                    <div className="mt-4">
                      <a
                        href={`https://maps.google.com/?q=${result.gps_preview.bounding_box.center_lat},${result.gps_preview.bounding_box.center_lon}&z=15`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors"
                      >
                        🗺️ View on Google Maps
                      </a>
                    </div>
                  )}

                  {/* Sampling Note */}
                  {result.gps_preview.sampling_note && (
                    <div className="mt-4 text-xs text-gray-500">
                      📊 {result.gps_preview.sampling_note}
                    </div>
                  )}
                </div>
              )}

              {/* Metadata */}
              {result.metadata && Object.keys(result.metadata).length > 0 && (
                <div className="bg-gray-50 p-4 rounded-lg">
                  <h3 className="text-lg font-medium text-gray-900 mb-3">Metadata</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
                    {Object.entries(result.metadata).map(([key, value]) => (
                      <div key={key}>
                        <span className="font-medium">{key}:</span> {value}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}