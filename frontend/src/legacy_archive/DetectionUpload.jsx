import React, { useState } from 'react';
import { UploadCloud, CheckCircle, AlertTriangle, Cpu, Image as ImageIcon, Zap } from 'lucide-react';
import { scanShelfImage } from '../services/api';

export default function DetectionUpload({ shelves, initialShelfCode, onScanSuccess }) {
  const [selectedShelf, setSelectedShelf] = useState(initialShelfCode || (shelves[0]?.shelf_code || 'SHELF-A1'));
  const [confidence, setConfidence] = useState(0.35);
  const [enhanceLighting, setEnhanceLighting] = useState(true);
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [scanResult, setScanResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setScanResult(null);
      setError(null);
    }
  };

  const handleRunInference = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError('Please select or upload a shelf photograph first.');
      return;
    }

    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append('shelf_code', selectedShelf);
    formData.append('confidence_threshold', confidence);
    formData.append('enhance_lighting', enhanceLighting);
    formData.append('file', selectedFile);

    try {
      const data = await scanShelfImage(formData);
      setScanResult(data);
      if (onScanSuccess) onScanSuccess();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || 'Inference error during shelf analysis.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Cpu size={22} color="#3b82f6" />
            <span>AI Computer Vision Shelf Scanner</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Powered by Ultralytics YOLOv8 & OpenCV image processing pipeline.
          </p>
        </div>
      </div>

      <div className="scanner-grid">
        {/* Left Column: Input Form & Dropzone */}
        <div>
          <form onSubmit={handleRunInference}>
            <div className="form-group">
              <label className="form-label">Target Shelf Bay</label>
              <select 
                className="form-select"
                value={selectedShelf}
                onChange={(e) => setSelectedShelf(e.target.value)}
              >
                {shelves.map((s) => (
                  <option key={s.shelf_code} value={s.shelf_code}>
                    {s.shelf_code} ({s.aisle} - Target: {s.target_coco_class})
                  </option>
                ))}
              </select>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem' }}>
              <div>
                <label className="form-label">Confidence: {Math.round(confidence * 100)}%</label>
                <input 
                  type="range" 
                  min="0.10" 
                  max="0.90" 
                  step="0.05"
                  value={confidence} 
                  onChange={(e) => setConfidence(parseFloat(e.target.value))}
                  style={{ width: '100%' }}
                />
              </div>

              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '1.2rem' }}>
                <input 
                  type="checkbox" 
                  id="enhanceLighting"
                  checked={enhanceLighting} 
                  onChange={(e) => setEnhanceLighting(e.target.checked)}
                />
                <label htmlFor="enhanceLighting" style={{ fontSize: '0.85rem', cursor: 'pointer' }}>
                  CLAHE Light Enhancement
                </label>
              </div>
            </div>

            {/* Dropzone */}
            <div 
              className="dropzone"
              onClick={() => document.getElementById('shelf-file-input').click()}
            >
              <UploadCloud size={36} color="#3b82f6" style={{ margin: '0 auto 0.5rem' }} />
              <div style={{ fontWeight: 600 }}>Click to select shelf image</div>
              <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '0.25rem' }}>
                Supports JPG, PNG (High resolution shelf photos recommended)
              </div>
              <input 
                id="shelf-file-input"
                type="file" 
                accept="image/*"
                onChange={handleFileChange}
                style={{ display: 'none' }}
              />
            </div>

            {selectedFile && (
              <div style={{ marginTop: '0.75rem', fontSize: '0.82rem', color: '#60a5fa' }}>
                Selected file: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
              </div>
            )}

            {error && (
              <div style={{ marginTop: '1rem', padding: '0.75rem', background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.3)', borderRadius: '8px', color: '#ef4444', fontSize: '0.85rem' }}>
                {error}
              </div>
            )}

            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={loading || !selectedFile}
              style={{ width: '100%', marginTop: '1.25rem', justifyContent: 'center' }}
            >
              <Zap size={16} />
              <span>{loading ? 'Running YOLO Inference...' : 'Analyze Shelf Inventory'}</span>
            </button>
          </form>
        </div>

        {/* Right Column: Visual Result / Preview */}
        <div>
          {scanResult ? (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>Annotated Vision Output</div>
                <div style={{ fontSize: '0.8rem', color: '#10b981', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                  <Cpu size={14} />
                  <span>Inference: {scanResult.processing_time_ms} ms</span>
                </div>
              </div>

              <div className="image-preview-container">
                <img src={scanResult.annotated_image_url} alt="Annotated Shelf" />
              </div>

              {/* Scan Metrics */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.75rem', marginTop: '1rem' }}>
                <div style={{ background: '#0f172a', padding: '0.75rem', borderRadius: '8px', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Detected Items</div>
                  <div style={{ fontSize: '1.35rem', fontWeight: 800, color: '#3b82f6' }}>
                    {scanResult.detected_count} / {scanResult.capacity}
                  </div>
                </div>
                <div style={{ background: '#0f172a', padding: '0.75rem', borderRadius: '8px', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Fill Rate</div>
                  <div style={{ fontSize: '1.35rem', fontWeight: 800, color: scanResult.occupancy_rate < 30 ? '#f59e0b' : '#10b981' }}>
                    {scanResult.occupancy_rate}%
                  </div>
                </div>
                <div style={{ background: '#0f172a', padding: '0.75rem', borderRadius: '8px', textAlign: 'center' }}>
                  <div style={{ fontSize: '0.75rem', color: '#94a3b8' }}>Audit Status</div>
                  <span className={`badge badge-${scanResult.status}`} style={{ marginTop: '0.25rem', display: 'inline-block' }}>
                    {scanResult.status.replace(/_/g, ' ')}
                  </span>
                </div>
              </div>

              {/* Alerts triggered */}
              {scanResult.alerts_triggered?.length > 0 && (
                <div style={{ marginTop: '1rem' }}>
                  <div style={{ fontSize: '0.8rem', fontWeight: 700, color: '#ef4444', marginBottom: '0.4rem' }}>
                    Triggered Intelligence Alerts:
                  </div>
                  {scanResult.alerts_triggered.map((msg, idx) => (
                    <div key={idx} style={{ padding: '0.5rem 0.75rem', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.25)', borderRadius: '6px', fontSize: '0.8rem', color: '#fca5a5', marginBottom: '0.35rem' }}>
                      {msg}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : previewUrl ? (
            <div>
              <div style={{ fontWeight: 700, fontSize: '0.95rem', marginBottom: '0.75rem' }}>Image Preview (Pre-inference)</div>
              <div className="image-preview-container">
                <img src={previewUrl} alt="Preview" />
              </div>
            </div>
          ) : (
            <div style={{ height: '100%', minHeight: '300px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', border: '1px solid var(--border-color)', borderRadius: '12px', background: 'rgba(15, 23, 42, 0.3)', color: '#64748b' }}>
              <ImageIcon size={48} strokeWidth={1} style={{ marginBottom: '0.75rem' }} />
              <div>Upload a shelf image to view AI detection & bounding boxes</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
