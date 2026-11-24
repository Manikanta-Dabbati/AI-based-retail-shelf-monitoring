import React, { useState, useEffect } from 'react';
import {
  History,
  Image as ImageIcon,
  Video,
  Clock,
  MapPin,
  ExternalLink,
  X,
  Search,
  Filter,
} from 'lucide-react';
import { getDetectionHistory } from '../services/api';

export default function DetectionHistoryView() {
  const [historyList, setHistoryList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [mediaFilter, setMediaFilter] = useState('ALL');
  const [searchTerm, setSearchTerm] = useState('');

  // Media Inspection Modal
  const [activeMedia, setActiveMedia] = useState(null);

  const fetchHistory = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getDetectionHistory({ limit: 100 });
      setHistoryList(data.records || []);
    } catch (err) {
      console.error(err);
      setError(err.message || 'Failed to retrieve detection history.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const filteredHistory = historyList.filter((item) => {
    const matchesMedia = mediaFilter === 'ALL' || item.media_type === mediaFilter;
    const matchesSearch =
      searchTerm === '' ||
      (item.shelf_location && item.shelf_location.toLowerCase().includes(searchTerm.toLowerCase()));
    return matchesMedia && matchesSearch;
  });

  const formatTimestamp = (isoStr) => {
    if (!isoStr) return 'N/A';
    return new Date(isoStr).toLocaleString([], {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };

  const getMediaUrl = (filename) => {
    if (!filename) return null;
    if (filename.startsWith('http://') || filename.startsWith('https://') || filename.startsWith('/')) {
      return filename;
    }
    return `/static/outputs/${filename}`;
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            <History size={22} color="#f472b6" />
            <span>Computer Vision Detection History</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Archived logs of previously processed shelf photographs, video streams, and object counts.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <select
            className="form-select"
            style={{ width: 'auto', padding: '0.45rem 0.85rem' }}
            value={mediaFilter}
            onChange={(e) => setMediaFilter(e.target.value)}
          >
            <option value="ALL">All Media Types</option>
            <option value="IMAGE">Photos Only</option>
            <option value="VIDEO">Videos Only</option>
          </select>

          <button className="btn btn-secondary btn-sm" onClick={fetchHistory}>
            Refresh
          </button>
        </div>
      </div>

      {error && <div className="toast-error">{error}</div>}

      {/* Search Bar */}
      <div style={{ marginBottom: '1.25rem', maxWidth: '350px' }}>
        <input
          className="form-input"
          placeholder="Filter by shelf location..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
        />
      </div>

      {loading ? (
        <div style={{ textAlign: 'center', padding: '3rem', color: '#94a3b8' }}>
          Loading detection audit logs...
        </div>
      ) : filteredHistory.length === 0 ? (
        <div className="empty-state">
          <History size={48} className="empty-state-icon" />
          <div className="empty-state-title">No detection archives found</div>
          <p style={{ fontSize: '0.85rem' }}>
            Run an AI shelf scan under the 'Product Detection' tab to generate detection history records.
          </p>
        </div>
      ) : (
        <div className="table-responsive">
          <table className="custom-table">
          <thead>
            <tr>
              <th>Media</th>
              <th>Shelf Location</th>
              <th>Detected Object Counts</th>
              <th>Total Units</th>
              <th>Latency</th>
              <th>Processed Timestamp</th>
              <th>Visual Artifact</th>
            </tr>
          </thead>
          <tbody>
            {filteredHistory.map((item) => {
              const detectedItems = item.detected_items || {};
              const classEntries = Object.entries(detectedItems);

              return (
                <tr key={item.id}>
                  <td>
                    <span
                      className="badge"
                      style={{
                        background: item.media_type === 'IMAGE' ? 'rgba(244, 114, 182, 0.15)' : 'rgba(168, 85, 247, 0.15)',
                        color: item.media_type === 'IMAGE' ? '#f9a8d4' : '#c084fc',
                        border: `1px solid ${item.media_type === 'IMAGE' ? 'rgba(244, 114, 182, 0.3)' : 'rgba(168, 85, 247, 0.3)'}`,
                      }}
                    >
                      {item.media_type === 'IMAGE' ? <ImageIcon size={12} /> : <Video size={12} />}
                      {item.media_type}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--text-primary)' }}>
                      <MapPin size={13} color="#94a3b8" />
                      <span>{item.shelf_location || 'N/A'}</span>
                    </div>
                  </td>
                  <td>
                    {classEntries.length > 0 ? (
                      <div style={{ display: 'flex', gap: '0.35rem', flexWrap: 'wrap' }}>
                        {classEntries.map(([cls, cnt]) => (
                          <span
                            key={cls}
                            style={{
                              background: 'var(--bg-secondary)',
                              border: '1px solid var(--border-color)',
                              padding: '0.15rem 0.5rem',
                              borderRadius: '4px',
                              fontSize: '0.78rem',
                            }}
                          >
                            <strong style={{ color: '#f9a8d4' }}>{cnt}</strong> {cls}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <span style={{ color: '#ef4444', fontSize: '0.8rem', fontWeight: 600 }}>0 objects detected</span>
                    )}
                  </td>
                  <td style={{ fontWeight: 800, color: 'var(--text-primary)', fontSize: '0.95rem' }}>
                    {item.total_detected}
                  </td>
                  <td style={{ fontSize: '0.82rem', color: '#10b981', fontWeight: 600 }}>
                    {item.processing_time_ms} ms
                  </td>
                  <td style={{ fontSize: '0.8rem', color: '#94a3b8', whiteSpace: 'nowrap' }}>
                    {formatTimestamp(item.timestamp)}
                  </td>
                  <td>
                    {item.annotated_path ? (
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => setActiveMedia(item)}
                      >
                        <ExternalLink size={13} />
                        <span>Inspect</span>
                      </button>
                    ) : (
                      <span style={{ fontSize: '0.78rem', color: '#64748b' }}>No output</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    )}

      {/* Media Inspection Modal */}
      {activeMedia && (
        <div className="modal-overlay" onClick={() => setActiveMedia(null)}>
          <div className="modal-content" style={{ maxWidth: '780px' }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <div>
                <h3 style={{ fontSize: '1.1rem', fontWeight: 800 }}>
                  Detection Artifact • {activeMedia.shelf_location}
                </h3>
                <div style={{ fontSize: '0.78rem', color: '#94a3b8' }}>
                  {formatTimestamp(activeMedia.timestamp)} • Latency: {activeMedia.processing_time_ms} ms
                </div>
              </div>
              <button
                type="button"
                onClick={() => setActiveMedia(null)}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            <div className="media-preview-container" style={{ marginBottom: '1rem' }}>
              {activeMedia.media_type === 'IMAGE' ? (
                <img src={getMediaUrl(activeMedia.annotated_path)} alt="Annotated View" />
              ) : (
                <video src={getMediaUrl(activeMedia.annotated_path)} controls autoPlay />
              )}
            </div>

            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: '0.85rem' }}>
                Total Localized Objects: <strong style={{ color: '#f472b6' }}>{activeMedia.total_detected}</strong>
              </div>
              <a
                href={getMediaUrl(activeMedia.annotated_path)}
                target="_blank"
                rel="noreferrer"
                className="btn btn-primary btn-sm"
              >
                <ExternalLink size={14} />
                <span>Open Raw Output in New Tab</span>
              </a>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
