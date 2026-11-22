import React from 'react';
import { Store, Activity, Bell, RefreshCw } from 'lucide-react';

export default function Navbar({ health, alertCount, onRefresh, syncing }) {
  const isHealthy = health?.status === 'healthy';

  return (
    <nav className="navbar">
      <div className="brand" onClick={() => window.location.reload()}>
        <Store size={26} color="#3b82f6" />
        <span>
          RETAIL<span style={{ color: '#3b82f6' }}>VISION</span> AI
        </span>
        <span className="brand-badge">Intelligence System</span>
      </div>

      <div className="nav-actions">
        <div className="status-pill">
          <span className="status-dot" style={{ background: isHealthy ? '#10b981' : '#f59e0b' }}></span>
          <span>{isHealthy ? 'FastAPI & YOLO Online' : 'Connecting to Backend...'}</span>
        </div>

        {alertCount > 0 && (
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '0.4rem',
              padding: '0.35rem 0.75rem',
              background: 'rgba(239, 68, 68, 0.15)',
              border: '1px solid rgba(239, 68, 68, 0.3)',
              borderRadius: '9999px',
              color: '#ef4444',
              fontSize: '0.8rem',
              fontWeight: '700',
            }}
          >
            <Bell size={14} />
            <span>{alertCount} Active Alerts</span>
          </div>
        )}

        <button
          className="btn btn-secondary btn-sm"
          onClick={onRefresh}
          disabled={syncing}
          title="Refresh Data"
        >
          <RefreshCw size={14} style={{ animation: syncing ? 'spin 1s linear infinite' : 'none' }} />
          <span>{syncing ? 'Syncing...' : 'Sync'}</span>
        </button>
      </div>
    </nav>
  );
}
