'use client';

import React, { useEffect } from 'react';

const GpsMap = ({ coordinates, boundingBox, className = "" }) => {
  const mapId = 'gps-map';

  useEffect(() => {
    // Only run on client side
    if (typeof window === 'undefined' || !coordinates?.length) return;

    // Dynamic import to avoid SSR issues with Leaflet
    const initializeMap = async () => {
      const L = (await import('leaflet')).default;
      
      // Import Leaflet CSS
      await import('leaflet/dist/leaflet.css');

      // Fix for default marker icons in React
      delete L.Icon.Default.prototype._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
        iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
        shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
      });

      // Remove existing map if it exists
      const existingMap = document.getElementById(mapId)?._leaflet_map;
      if (existingMap) {
        existingMap.remove();
      }

      // Create map
      const map = L.map(mapId, {
        zoomControl: true,
        scrollWheelZoom: true,
      });

      // Add OpenStreetMap tiles
      L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors',
        maxZoom: 19,
      }).addTo(map);

      // Convert coordinates to Leaflet LatLng format
      const latlngs = coordinates.map(coord => [coord.latitude, coord.longitude]);

      if (latlngs.length > 0) {
        // Create polyline for the route
        const polyline = L.polyline(latlngs, {
          color: '#2563eb',
          weight: 4,
          opacity: 0.8,
          smoothFactor: 1.0
        }).addTo(map);

        // Add start marker (green)
        L.marker(latlngs[0], {
          icon: L.icon({
            iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
            shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
            iconSize: [25, 41],
            iconAnchor: [12, 41],
            popupAnchor: [1, -34],
            shadowSize: [41, 41]
          })
        }).bindPopup(`<b>Start</b><br/>Time: ${new Date(coordinates[0].timestamp).toLocaleString()}`).addTo(map);

        // Add end marker (red) if more than one point
        if (latlngs.length > 1) {
          L.marker(latlngs[latlngs.length - 1], {
            icon: L.icon({
              iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
              shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
              iconSize: [25, 41],
              iconAnchor: [12, 41],
              popupAnchor: [1, -34],
              shadowSize: [41, 41]
            })
          }).bindPopup(`<b>End</b><br/>Time: ${new Date(coordinates[coordinates.length - 1].timestamp).toLocaleString()}`).addTo(map);
        }

        // Fit map to show entire route with some padding
        map.fitBounds(polyline.getBounds(), { padding: [20, 20] });

        // Add some info to the map
        const info = L.control({ position: 'topright' });
        info.onAdd = function() {
          const div = L.DomUtil.create('div', 'info-control');
          div.style.background = 'rgba(255,255,255,0.9)';
          div.style.padding = '8px';
          div.style.borderRadius = '4px';
          div.style.fontSize = '12px';
          div.innerHTML = `
            <b>GPS Route</b><br/>
            Points: ${coordinates.length}<br/>
            Duration: ${Math.round((new Date(coordinates[coordinates.length - 1].timestamp) - new Date(coordinates[0].timestamp)) / 1000 / 60)} min
          `;
          return div;
        };
        info.addTo(map);
      }
    };

    initializeMap();
  }, [coordinates, boundingBox]);

  if (!coordinates?.length) {
    return (
      <div className={`bg-gray-100 border rounded-lg p-8 text-center ${className}`}>
        <div className="text-gray-500">
          <div className="text-4xl mb-2">🗺️</div>
          <div>No GPS coordinates available for mapping</div>
        </div>
      </div>
    );
  }

  return (
    <div className={className}>
      <div 
        id={mapId} 
        style={{ height: '400px', width: '100%' }}
        className="rounded-lg border"
      />
    </div>
  );
};

export default GpsMap;