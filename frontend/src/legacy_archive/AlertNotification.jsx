import React, { useState } from 'react';
import { Bell, Check, ShieldAlert, AlertTriangle, Info, CheckCheck } from 'lucide-react';
import { acknowledgeAlert, acknowledgeAllAlerts } from '../services/api';

export default function AlertNotification({ alerts, onAlertsUpdated }) {
  const [filterSeverity, setFilterSeverity] = useState('ALL');
  const [unackOnly, setUnackOnly] = useState(true);
  const [loading, setLoading] = useState(false);

  const handleAcknowledge = async (id) => {
    try {
      await acknowledgeAlert(id);
      if (onAlertsUpdated) onAlertsUpdated();
    } catch (err) {
      console.error('Failed to acknowledge alert:', err);
    }
  };

  const handleAcknowledgeAll = async () => {
    try {
      setLoading(true);
      await acknowledgeAllAlerts();
      if (onAlertsUpdated) onAlertsUpdated();
    } catch (err) {
      console.error('Failed to acknowledge all:', err);
    } finally {
      setLoading(false);
    }
  };

  const filteredAlerts = (alerts || []).filter((a) => {
    if (unackOnly && a.is_acknowledged) return false;
    if (filterSeverity !== 'ALL' && a.severity !== filterSeverity) return false;
    return true;
  });

  const getSeverityBadge = (sev) => {
    switch (sev) {
      case 'CRITICAL':
        return <span className="badge badge-OUT_OF_STOCK"><ShieldAlert size={12} style={{ display: 'inline', marginRight: 4 }} />CRITICAL</span>;
      case 'WARNING':
        return <span className="badge badge-LOW_STOCK"><AlertTriangle size={12} style={{ display: 'inline', marginRight: 4 }} />WARNING</span>;
      default:
        return <span className="badge badge-OVERSTOCKED"><Info size={12} style={{ display: 'inline', marginRight: 4 }} />INFO</span>;
    }
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Bell size={22} color="#ef4444" />
            <span>Store Alerts & Restock Dispatch</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Automated intelligence notifications for Out-of-Stock shelves and anomalies.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <select 
            className="form-select" 
            style={{ width: 'auto', padding: '0.4rem 0.8rem', fontSize: '0.85rem' }}
            value={filterSeverity}
            onChange={(e) => setFilterSeverity(e.target.value)}
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">Critical Only</option>
            <option value="WARNING">Warnings</option>
            <option value="INFO">Info</option>
          </select>

          <button 
            className="btn btn-secondary btn-sm"
            onClick={() => setUnackOnly(!unackOnly)}
          >
            {unackOnly ? 'Showing Unacknowledged' : 'Showing All'}
          </button>

          <button 
            className="btn btn-primary btn-sm"
            onClick={handleAcknowledgeAll}
            disabled={loading || filteredAlerts.length === 0}
          >
            <CheckCheck size={14} />
            <span>Acknowledge All</span>
          </button>
        </div>
      </div>

      {filteredAlerts.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '3rem 1rem', color: '#64748b' }}>
          <Check size={40} color="#10b981" style={{ margin: '0 auto 0.5rem' }} />
          <div style={{ fontSize: '1rem', fontWeight: 600, color: '#f8fafc' }}>All clear! No pending alerts.</div>
          <div style={{ fontSize: '0.85rem', marginTop: '0.25rem' }}>All monitored shelves are operating within normal parameters.</div>
        </div>
      ) : (
        <table className="custom-table">
          <thead>
            <tr>
              <th>Severity</th>
              <th>Shelf</th>
              <th>Message</th>
              <th>Time</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {filteredAlerts.map((alert) => (
              <tr key={alert.id} style={{ opacity: alert.is_acknowledged ? 0.6 : 1 }}>
                <td>{getSeverityBadge(alert.severity)}</td>
                <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#60a5fa' }}>
                  {alert.shelf_code || 'N/A'}
                </td>
                <td style={{ fontWeight: alert.is_acknowledged ? 400 : 600 }}>
                  {alert.message}
                </td>
                <td style={{ fontSize: '0.8rem', color: '#94a3b8' }}>
                  {new Date(alert.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </td>
                <td>
                  {!alert.is_acknowledged ? (
                    <button 
                      className="btn btn-secondary btn-sm"
                      onClick={() => handleAcknowledge(alert.id)}
                    >
                      <Check size={12} />
                      <span>Acknowledge</span>
                    </button>
                  ) : (
                    <span style={{ fontSize: '0.78rem', color: '#64748b' }}>Resolved</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
