import React, { useState, useEffect } from 'react';
import {
  UploadCloud,
  Cpu,
  Image as ImageIcon,
  Video,
  Zap,
  CheckCircle2,
  AlertTriangle,
  Info,
  Clock,
  Layers,
  Sparkles,
} from 'lucide-react';
import { detectImage, detectVideo, getModelInfo } from '../services/api';
import { getPhysicalStockHealth } from '../utils/inventoryHealth';

const COMMON_RETAIL_CLASSES = [
  'product_facing',
  'bottle',
  'cup',
  'wine glass',
  'bowl',
  'banana',
  'apple',
  'sandwich',
  'orange',
  'broccoli',
  'carrot',
  'pizza',
  'donut',
  'cake',
  'book',
  'scissors',
];

export default function ProductDetection({ inventory, initialLocation, onDetectionComplete }) {
  const [mediaMode, setMediaMode] = useState('IMAGE'); // 'IMAGE' | 'VIDEO'
  const [detectionMode, setDetectionMode] = useState('retail'); // 'retail' | 'coco'
  const [shelfLocation, setShelfLocation] = useState(initialLocation || inventory[0]?.shelf_location || 'SHELF-A1');
  const [targetClass, setTargetClass] = useState('product_facing');
  const [confidence, setConfidence] = useState(0.50);
  const [enhanceLighting, setEnhanceLighting] = useState(true);
  const [sampleInterval, setSampleInterval] = useState(5);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [modelInfo, setModelInfo] = useState(null);

  useEffect(() => {
    let isMounted = true;
    getModelInfo(detectionMode)
      .then((data) => {
        if (isMounted) setModelInfo(data);
      })
      .catch((err) => console.warn('Could not fetch model info:', err));
    return () => {
      isMounted = false;
    };
  }, [detectionMode]);

  const handleDetectionModeChange = (mode) => {
    setDetectionMode(mode);
    if (mode === 'retail') {
      setTargetClass('product_facing');
    } else if (targetClass === 'product_facing') {
      setTargetClass('bottle');
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setSelectedFile(file);
      setPreviewUrl(URL.createObjectURL(file));
      setResult(null);
      setError(null);
    }
  };

  const handleRunInference = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError(`Please select a shelf ${mediaMode.toLowerCase()} file first.`);
      return;
    }

    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('shelf_location', shelfLocation);
    formData.append('confidence_threshold', confidence);
    formData.append('target_class', targetClass);
    formData.append('detection_mode', detectionMode);

    try {
      let data;
      if (mediaMode === 'IMAGE') {
        formData.append('enhance_lighting', enhanceLighting);
        data = await detectImage(formData);
      } else {
        formData.append('sample_interval', sampleInterval);
        data = await detectVideo(formData);
      }

      setResult(data);
      if (onDetectionComplete) {
        onDetectionComplete();
      }
    } catch (err) {
      console.error('Detection failure:', err);
      setError(err.message || 'Error occurred while running YOLO computer vision inference.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            <Cpu size={22} color="#f472b6" />
            <span>AI Shelf Camera Scanner</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Scan shelf photos or videos to count items, detect empty gaps, and check restock needs.
          </p>
        </div>

        {/* Media Mode Selector */}
        <div style={{ display: 'flex', background: 'var(--bg-secondary)', padding: '4px', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
          <button
            type="button"
            className={`btn btn-sm ${mediaMode === 'IMAGE' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: '6px' }}
            onClick={() => {
              setMediaMode('IMAGE');
              setSelectedFile(null);
              setPreviewUrl(null);
              setResult(null);
              setError(null);
            }}
          >
            <ImageIcon size={14} />
            <span>Shelf Image</span>
          </button>
          <button
            type="button"
            className={`btn btn-sm ${mediaMode === 'VIDEO' ? 'btn-primary' : 'btn-secondary'}`}
            style={{ borderRadius: '6px' }}
            onClick={() => {
              setMediaMode('VIDEO');
              setSelectedFile(null);
              setPreviewUrl(null);
              setResult(null);
              setError(null);
            }}
          >
            <Video size={14} />
            <span>Shelf Video</span>
          </button>
        </div>
      </div>

      <div className="detection-grid">
        {/* Left Form Column */}
        <div>
          {/* Model Selection Card */}
          <div style={{ marginBottom: '1.25rem', padding: '0.85rem 1rem', background: 'var(--bg-secondary)', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.6rem' }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 700, color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                <Sparkles size={16} color="#f472b6" />
                <span>YOLOv8 Neural Detection Model</span>
              </div>
              <span style={{ fontSize: '0.72rem', padding: '2px 8px', borderRadius: '4px', background: detectionMode === 'retail' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(148, 163, 184, 0.2)', color: detectionMode === 'retail' ? '#10b981' : '#94a3b8', fontWeight: 600 }}>
                {detectionMode === 'retail'
                  ? `⚡ ${modelInfo?.benchmark_metrics?.recall || '88.96%'} Recall (Supermarket Benchmark)`
                  : 'Generic 80 Classes'}
              </span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <button
                type="button"
                className={`btn btn-sm ${detectionMode === 'retail' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '0.45rem' }}
                onClick={() => handleDetectionModeChange('retail')}
              >
                <CheckCircle2 size={13} />
                <span>Retail Model (Fine-Tuned)</span>
              </button>
              <button
                type="button"
                className={`btn btn-sm ${detectionMode === 'coco' ? 'btn-primary' : 'btn-secondary'}`}
                style={{ justifyContent: 'center', fontSize: '0.8rem', padding: '0.45rem' }}
                onClick={() => handleDetectionModeChange('coco')}
              >
                <Layers size={13} />
                <span>Standard COCO Detector</span>
              </button>
            </div>
            <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.55rem', lineHeight: '1.4' }}>
              {detectionMode === 'retail' ? (
                <span>
                  ✨ <strong>YOLOv8n-Retail</strong>: Fine-tuned on dense retail product packaging (boxes, bottles, cans, snacks).
                  Verified benchmark: <strong>88.96% recall</strong>, <strong>81.43% mAP50</strong> (Ultralytics sweep: <strong>82.69% mAP50</strong>), and <strong>7.80 MAE</strong> on locked 10-image supermarket test set.
                </span>
              ) : (
                <span>
                  ⚠️ <strong>Pretrained YOLOv8n COCO</strong>: Generic 80 categories (bottles, cups, fruits).
                  Benchmark: <strong>0.00% recall</strong> on packaged supermarket shelf boxes (mAP50: <strong>1.18%</strong>, MAE: <strong>32.80</strong>).
                </span>
              )}
            </div>
          </div>

          <form onSubmit={handleRunInference}>
            <div className="form-group">
              <label className="form-label">Select Store Shelf to Scan</label>
              <select
                className="form-select"
                value={shelfLocation}
                onChange={(e) => setShelfLocation(e.target.value)}
              >
                {(inventory || []).map((item) => {
                  const loc = item.shelf_location || item.shelf_code;
                  return (
                    <option key={loc} value={loc}>
                      {loc} ({item.product_name || item.product_sku || 'Unassigned'})
                    </option>
                  );
                })}
              </select>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
              <div className="form-group">
                <label className="form-label">Product Type to Detect</label>
                <select
                  className="form-select"
                  value={targetClass}
                  onChange={(e) => setTargetClass(e.target.value)}
                >
                  {COMMON_RETAIL_CLASSES.map((cls) => (
                    <option key={cls} value={cls}>
                      {cls}
                    </option>
                  ))}
                </select>
                <div style={{ fontSize: '0.72rem', color: '#64748b', marginTop: '4px' }}>
                  {targetClass === 'product_facing'
                    ? '📍 Generic facing detection. Individual SKU is bound via the selected Bay planogram.'
                    : '🔍 Object class localization filter.'}
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">
                  Detection Sensitivity: {Math.round(confidence * 100)}%
                </label>
                <input
                  type="range"
                  min="0.10"
                  max="0.85"
                  step="0.05"
                  value={confidence}
                  onChange={(e) => setConfidence(parseFloat(e.target.value))}
                  style={{ width: '100%', marginTop: '6px' }}
                />
              </div>
            </div>

            {mediaMode === 'IMAGE' ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1.25rem' }}>
                <input
                  type="checkbox"
                  id="claheToggle"
                  checked={enhanceLighting}
                  onChange={(e) => setEnhanceLighting(e.target.checked)}
                />
                <label htmlFor="claheToggle" style={{ fontSize: '0.85rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                  <Sparkles size={14} color="#f59e0b" />
                  <span>Improve Low-Light Visibility (for dark shelves)</span>
                </label>
              </div>
            ) : (
              <div className="form-group">
                <label className="form-label">
                  Video Scan Frequency: Every {sampleInterval} frames
                </label>
                <input
                  type="range"
                  min="1"
                  max="15"
                  step="1"
                  value={sampleInterval}
                  onChange={(e) => setSampleInterval(parseInt(e.target.value))}
                  style={{ width: '100%' }}
                />
              </div>
            )}

            {/* Dropzone */}
            <div
              className="dropzone"
              onClick={() => document.getElementById('media-upload-input').click()}
            >
              <UploadCloud size={40} color="#f472b6" style={{ margin: '0 auto 0.5rem' }} />
              <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>
                Click or Drop Shelf {mediaMode === 'IMAGE' ? 'Photo' : 'Video'}
              </div>
              <div style={{ fontSize: '0.78rem', color: '#64748b', marginTop: '0.3rem' }}>
                {mediaMode === 'IMAGE'
                  ? 'Accepts JPEG, PNG, WebP shelf photos'
                  : 'Accepts MP4, AVI, MOV shelf videos'}
              </div>
              <input
                id="media-upload-input"
                type="file"
                accept={mediaMode === 'IMAGE' ? 'image/*' : 'video/*'}
                onChange={handleFileChange}
                style={{ display: 'none' }}
              />
            </div>

            {selectedFile && (
              <div style={{ marginTop: '0.75rem', fontSize: '0.82rem', color: '#f9a8d4', fontWeight: 600 }}>
                Selected: {selectedFile.name} ({(selectedFile.size / 1024).toFixed(1)} KB)
              </div>
            )}

            {error && <div className="toast-error" style={{ marginTop: '1rem' }}>{error}</div>}

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading || !selectedFile}
              style={{ width: '100%', marginTop: '1.25rem', justifyContent: 'center' }}
            >
              <Zap size={16} />
              <span>
                {loading
                  ? `Processing ${mediaMode === 'IMAGE' ? 'Image' : 'Video'} via YOLO...`
                  : `Scan ${shelfLocation} with AI Camera`}
              </span>
            </button>
          </form>
        </div>

        {/* Right Output Results Column */}
        <div>
          {result ? (
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                <div>
                  <div style={{ fontWeight: 800, fontSize: '1rem' }}>AI Camera Scan Result</div>
                  <div style={{ fontSize: '0.75rem', color: '#f9a8d4', fontWeight: 600, marginTop: '2px' }}>
                    Engine: {result.model_name || (result.detection_mode === 'retail' ? 'retail_product_facing_best.pt' : 'yolov8n.pt')} ({result.detection_mode?.toUpperCase() || 'RETAIL'})
                  </div>
                </div>
                <div style={{ fontSize: '0.82rem', color: '#10b981', display: 'flex', alignItems: 'center', gap: '0.35rem', fontWeight: 600 }}>
                  <Clock size={14} />
                  <span>Latency: {result.processing_time_ms} ms</span>
                </div>
              </div>

              {/* Annotated Media Display */}
              <div className="media-preview-container">
                {result.media_type === 'IMAGE' ? (
                  <img src={result.annotated_image_url} alt="Annotated Shelf" />
                ) : (
                  <video src={result.annotated_video_url || result.original_video_url} controls />
                )}
              </div>

              {/* Real-time Telemetry Metrics & Observation Banners */}
              {result.is_duplicate_scan && (
                <div style={{ marginTop: '0.75rem', padding: '0.75rem 1rem', background: 'rgba(244, 114, 182, 0.15)', border: '1px solid rgba(244, 114, 182, 0.4)', borderRadius: '8px', color: '#fbcfe8', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <Info size={18} color="#f472b6" style={{ flexShrink: 0 }} />
                  <div>
                    <strong>Repeated Image Observation:</strong> Identical image content detected (SHA-256 match). Observation logged without advancing physical confirmation counters.
                  </div>
                </div>
              )}

              {result.empty_spaces_count > 0 && (
                <div style={{ marginTop: '0.75rem', padding: '0.75rem 1rem', background: 'rgba(244, 63, 94, 0.12)', border: '1px solid rgba(244, 63, 94, 0.35)', borderRadius: '8px', color: '#fda4af', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <AlertTriangle size={18} color="#f43f5e" style={{ flexShrink: 0 }} />
                  <div>
                    <strong>Visual Shelf Gap Detection:</strong> Located <strong>{result.empty_spaces_count} empty shelf space(s)</strong>. Dashed demarcation lines indicate approximately <strong>~{result.estimated_missing_items} missing product facing(s)</strong>.
                  </div>
                </div>
              )}

              {result.confidence_status === 'UNCONFIRMED_ZERO' && (
                <div style={{ marginTop: '0.75rem', padding: '0.75rem 1rem', background: 'rgba(245, 158, 11, 0.15)', border: '1px solid rgba(245, 158, 11, 0.4)', borderRadius: '8px', color: '#fde68a', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <AlertTriangle size={18} color="#f59e0b" style={{ flexShrink: 0 }} />
                  <div>
                    <strong>Drop Anomaly Detected:</strong> Single scan localized 0 front facings on a previously stocked shelf. Trusted inventory ({result.current_stock} units) is preserved to prevent false out-of-stock alarms.
                  </div>
                </div>
              )}

              {result.confidence_status === 'CONFIRMED_FACINGS_EMPTY' && (
                <div style={{ marginTop: '0.75rem', padding: '0.75rem 1rem', background: 'rgba(239, 68, 68, 0.15)', border: '1px solid rgba(239, 68, 68, 0.4)', borderRadius: '8px', color: '#fca5a5', fontSize: '0.85rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <AlertTriangle size={18} color="#ef4444" style={{ flexShrink: 0 }} />
                  <div>
                    <strong>Confirmed Front Facings Empty:</strong> Visual front row is verified empty across multiple scans. Trusted store inventory ({result.current_stock} units) preserved pending associate replenishment or physical audit.
                  </div>
                </div>
              )}

              {/* Unrelated Foreign Objects Notice */}
              {result.foreign_count > 0 && (
                <div style={{ marginTop: '0.75rem', padding: '0.65rem 0.9rem', background: 'rgba(245, 158, 11, 0.12)', border: '1px solid rgba(245, 158, 11, 0.3)', borderRadius: '8px', color: '#fde68a', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <Layers size={16} color="#f59e0b" style={{ flexShrink: 0 }} />
                  <div>
                    <strong>Unrelated Predictions Separated ({result.foreign_count}):</strong> Localized {result.foreign_items?.join(', ')}. Foreign objects are excluded from target <em>{result.target_class || 'facing'}</em> inventory facings.
                  </div>
                </div>
              )}

              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: '0.75rem', marginTop: '1rem' }}>
                <div style={{ background: 'var(--bg-secondary)', padding: '0.85rem', borderRadius: '10px', textAlign: 'center', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>
                    {result.media_type === 'VIDEO' ? 'Aggregated Video Facings' : 'Camera Visual Facings'}
                  </div>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800, color: '#10b981' }}>
                    {result.visible_facings ?? result.target_count ?? 0} units
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: '2px' }}>
                    {result.media_type === 'VIDEO' ? 'Video Aggregate (Median)' : 'Current Scan'}
                  </div>
                </div>

                <div style={{ background: 'var(--bg-secondary)', padding: '0.85rem', borderRadius: '10px', textAlign: 'center', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>
                    {result.media_type === 'VIDEO' ? 'Video Visual Fill' : 'Scan Visual Fill'}
                  </div>
                  <div
                    style={{
                      fontSize: '1.3rem',
                      fontWeight: 800,
                      color: ((result.scan_occupancy_rate ?? ((result.target_count / (result.max_capacity || 20)) * 100)) < 30) ? '#f59e0b' : '#10b981',
                    }}
                  >
                    {result.scan_occupancy_rate ?? Math.round(((result.target_count || 0) / (result.max_capacity || 20)) * 100)}%
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: '2px' }}>
                    {(result.scan_visual_status || (result.target_count === 0 ? '0 DETECTED' : 'STOCKED')).replace(/_/g, ' ')}
                  </div>
                </div>

                <div style={{ background: 'var(--bg-secondary)', padding: '0.85rem', borderRadius: '10px', textAlign: 'center', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Trusted Physical Stock</div>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800, color: '#f472b6' }}>
                    {result.current_stock ?? 0} / {result.max_capacity}
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: '2px' }}>Store Stock State</div>
                </div>

                <div style={{ background: 'var(--bg-secondary)', padding: '0.85rem', borderRadius: '10px', textAlign: 'center', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Store Stock Health</div>
                  {(() => {
                    const physicalHealth = getPhysicalStockHealth(
                      result.current_stock ?? 0,
                      result.max_capacity ?? 20,
                      result.inventory_status,
                      result.occupancy_rate
                    );
                    return (
                      <>
                        <span
                          className={`badge badge-${physicalHealth}`}
                          style={{ marginTop: '0.25rem', display: 'inline-block' }}
                        >
                          {physicalHealth.replace(/_/g, ' ')}
                        </span>
                        <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: '2px' }}>
                          {result.inventory_status === 'UNCONFIRMED_STOCKOUT' ? (
                            <span style={{ color: '#f59e0b' }}>{result.occupancy_rate}% fill (Visual Warning)</span>
                          ) : (
                            `${result.occupancy_rate}% physical fill`
                          )}
                        </div>
                      </>
                    );
                  })()}
                </div>

                <div style={{ background: 'var(--bg-secondary)', padding: '0.85rem', borderRadius: '10px', textAlign: 'center', border: '1px solid var(--border-color)' }}>
                  <div style={{ fontSize: '0.72rem', color: '#94a3b8' }}>Empty Space Gaps</div>
                  <div style={{ fontSize: '1.3rem', fontWeight: 800, color: (result.empty_spaces_count > 0) ? '#f43f5e' : '#10b981' }}>
                    {result.empty_spaces_count ?? 0} gaps
                  </div>
                  <div style={{ fontSize: '0.7rem', color: '#64748b', marginTop: '2px' }}>
                    ~{result.estimated_missing_items ?? 0} missing units
                  </div>
                </div>
              </div>

              <div style={{ marginTop: '0.5rem', fontSize: '0.75rem', color: '#64748b', textAlign: 'center' }}>
                {result.media_type === 'VIDEO' ? (
                  <span>
                    ℹ️ <em>Observation Decoupling:</em> Video stream aggregated <strong>{result.visible_facings ?? result.target_count ?? 0} units</strong> ({result.scan_occupancy_rate}% fill rate) across {result.frames_processed} keyframes (average: {result.average_items_per_frame} items/frame{result.peak_items_per_frame ? `, peak: ${result.peak_items_per_frame}` : ''}). Frame-level video HUD indicates instantaneous keyframe detections. Store inventory maintains <strong>{result.current_stock ?? 0} units</strong> of trusted physical stock.
                  </span>
                ) : (
                  <span>
                    ℹ️ <em>Observation Decoupling:</em> Current scan localized <strong>{result.visible_facings ?? result.target_count ?? 0} units</strong> ({result.scan_occupancy_rate ?? Math.round(((result.target_count || 0) / (result.max_capacity || 20)) * 100)}% scan fill). Store inventory maintains <strong>{result.current_stock ?? 0} units</strong> of trusted physical stock.
                  </span>
                )}
              </div>

              {/* AI Model & Telemetry Verification Card */}
              <div style={{ marginTop: '1rem', padding: '0.75rem 1rem', background: 'var(--bg-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)', fontSize: '0.8rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                  <div style={{ fontWeight: 700, color: '#e2e8f0', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                    <Sparkles size={14} color="#f472b6" />
                    <span>AI Model & Telemetry Verification</span>
                  </div>
                  <span style={{ fontSize: '0.7rem', color: '#10b981', fontWeight: 600, background: 'rgba(16, 185, 129, 0.15)', padding: '2px 6px', borderRadius: '4px' }}>
                    Verified Architecture
                  </span>
                </div>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '0.6rem', color: 'var(--text-secondary)' }}>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Current Image Confidence: </span>
                    <strong style={{ color: '#f9a8d4' }}>
                      {result.detections?.length > 0
                        ? `${(result.detections.reduce((acc, d) => acc + d.confidence, 0) / result.detections.length * 100).toFixed(1)}% (mean across ${result.detections.length} boxes)`
                        : 'N/A (0 detections)'}
                    </strong>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>Active Model: </span>
                    <strong>{result.model_name || (result.detection_mode === 'retail' ? 'retail_product_facing_best.pt' : 'yolov8n.pt')}</strong>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>10-Bay Benchmark Recall: </span>
                    <strong>{result.detection_mode === 'retail' ? '88.96% (335 items @ conf=0.35)' : '0.00% (packaged boxes)'}</strong>
                  </div>
                  <div>
                    <span style={{ color: '#94a3b8' }}>50-Bay Independent Recall: </span>
                    <strong style={{ color: '#10b981' }}>{result.detection_mode === 'retail' ? '96.00% (1,775 items, mAP: 95.3%)' : '0.85%'}</strong>
                  </div>
                </div>
                <div style={{ marginTop: '0.5rem', fontSize: '0.72rem', color: '#64748b', lineHeight: '1.4', borderTop: '1px solid rgba(148, 163, 184, 0.15)', paddingTop: '0.4rem' }}>
                  ℹ️ <em>Telemetry Distinction:</em> Per-image confidence reflects YOLO neural bounding box localization certainty for this specific frame. Historical benchmark recall reflects held-out ground-truth test evaluation across 335 and 1,775 supermarket items. Product SKU is bound via the physical Bay planogram.
                </div>
              </div>

              {/* Alerts Triggered Notice */}
              {result.alerts_triggered?.length > 0 && (
                <div style={{ marginTop: '1rem' }}>
                  <div style={{ fontSize: '0.8rem', fontWeight: 700, color: '#ef4444', marginBottom: '0.4rem' }}>
                    Triggered Stock Alerts:
                  </div>
                  {result.alerts_triggered.map((msg, idx) => (
                    <div
                      key={idx}
                      style={{
                        padding: '0.55rem 0.85rem',
                        background: 'rgba(239, 68, 68, 0.12)',
                        border: '1px solid rgba(239, 68, 68, 0.3)',
                        borderRadius: '6px',
                        fontSize: '0.82rem',
                        color: '#fca5a5',
                        marginBottom: '0.35rem',
                      }}
                    >
                      {msg}
                    </div>
                  ))}
                </div>
              )}

              {/* Bounding Boxes Detail Table */}
              {result.detections?.length > 0 && (
                <div style={{ marginTop: '1.25rem' }}>
                  <div style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: '0.5rem', color: 'var(--text-primary)' }}>
                    Localized Bounding Boxes ({result.detections.length} objects)
                  </div>
                  <div style={{ maxHeight: '160px', overflowY: 'auto', overflowX: 'auto' }}>
                    <table className="custom-table" style={{ fontSize: '0.8rem' }}>
                      <thead>
                        <tr>
                          <th>Class</th>
                          <th>Confidence</th>
                          <th>Box (X1, Y1, X2, Y2)</th>
                        </tr>
                      </thead>
                      <tbody>
                        {result.detections.map((det, idx) => {
                          const isTarget = det.class_name.toLowerCase() === (result.target_class || '').toLowerCase() || (result.detection_mode === 'retail' && det.class_name.toLowerCase() === 'product_facing');
                          return (
                            <tr key={idx}>
                              <td style={{ fontWeight: 600, color: isTarget ? '#10b981' : '#f59e0b' }}>
                                {det.class_name} {isTarget ? '(Target)' : '(Foreign)'}
                              </td>
                              <td>{(det.confidence * 100).toFixed(1)}%</td>
                              <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: '#94a3b8' }}>
                                [{Math.round(det.x1)}, {Math.round(det.y1)}, {Math.round(det.x2)}, {Math.round(det.y2)}]
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          ) : previewUrl ? (
            <div>
              <div style={{ fontWeight: 800, fontSize: '0.95rem', marginBottom: '0.75rem' }}>
                Pre-inference Media Preview
              </div>
              <div className="media-preview-container">
                {mediaMode === 'IMAGE' ? (
                  <img src={previewUrl} alt="Preview" />
                ) : (
                  <video src={previewUrl} controls />
                )}
              </div>
            </div>
          ) : (
            <div className="empty-state" style={{ height: '100%', minHeight: '340px', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
              <ImageIcon size={52} strokeWidth={1} className="empty-state-icon" />
              <div className="empty-state-title">Ready for AI Inference</div>
              <p style={{ fontSize: '0.82rem', color: '#64748b', maxWidth: '300px', margin: '0 auto' }}>
                Select a shelf photo or video feed to run YOLOv8 product localization and automatic inventory updating.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
