import React from 'react';
import { Layers, Clock, AlertCircle } from 'lucide-react';

export default function ShelfMonitor({ shelves, onScanShelf }) {
  return (
    <div>
      <div className="panel-header">
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800 }}>Shelf Bays & Real-time Planogram</h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Live status of physical retail shelves monitored with YOLOv8 computer vision.
          </p>
        </div>
      </div>

      <div className="shelf-grid">
        {(shelves || []).map((shelf) => {
          const fill = shelf.last_occupancy_rate || 0;
          return (
            <div key={shelf.shelf_code} className="shelf-card">
              <div className="shelf-header">
                <div>
                  <div className="shelf-code">{shelf.shelf_code}</div>
                  <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                    {shelf.aisle} • {shelf.bay}
                  </div>
                </div>
                <span className={`badge badge-${shelf.status}`}>
                  {shelf.status.replace(/_/g, ' ')}
                </span>
              </div>

              <div style={{ margin: '1rem 0' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: '0.25rem' }}>
                  <span style={{ color: '#94a3b8' }}>Detected Inventory</span>
                  <span style={{ fontWeight: 700 }}>
                    {shelf.last_detected_count} / {shelf.capacity} items
                  </span>
                </div>
                <div className="progress-bar-container">
                  <div 
                    className="progress-bar-fill" 
                    style={{ 
                      width: `${Math.min(fill, 100)}%`,
                      background: fill === 0 ? '#ef4444' : fill < 30 ? '#f59e0b' : '#10b981'
                    }} 
                  />
                </div>
                <div style={{ textAlign: 'right', fontSize: '0.75rem', color: '#94a3b8' }}>
                  {fill.toFixed(1)}% Capacity Filled
                </div>
              </div>

              <div style={{ fontSize: '0.8rem', color: '#94a3b8', borderTop: '1px solid rgba(255,255,255,0.06)', paddingTop: '0.75rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <div>Target: <strong style={{ color: '#e2e8f0' }}>{shelf.target_coco_class}</strong></div>
                  <div style={{ fontSize: '0.72rem', color: '#64748b' }}>SKU: {shelf.target_sku || 'N/A'}</div>
                </div>
                <button 
                  className="btn btn-primary btn-sm"
                  onClick={() => onScanShelf(shelf.shelf_code)}
                >
                  Scan Now
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
