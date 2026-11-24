import React, { useState } from 'react';
import {
  Bell,
  Check,
  CheckCheck,
  ShieldAlert,
  AlertTriangle,
  Info,
  Clock,
  MapPin,
  Filter,
  Eye,
} from 'lucide-react';
import { acknowledgeAlert, resolveAlert, acknowledgeAllAlerts, resolveAllAlerts } from '../services/api';

export default function AlertsView({ alerts, onAlertsUpdated }) {
  const [filterSeverity, setFilterSeverity] = useState('ALL');
  const [unresolvedOnly, setUnresolvedOnly] = useState(true);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const handleAcknowledge = async (id) => {
    try {
      await acknowledgeAlert(id);
      setFeedback('Alert acknowledged (marked as seen).');
      if (onAlertsUpdated) onAlertsUpdated();
      setTimeout(() => setFeedback(null), 3500);
    } catch (err) {
      alert(`Failed to acknowledge alert: ${err.message}`);
    }
  };

  const handleResolve = async (id, alertType) => {
    try {
      await resolveAlert(id);
      if (alertType === 'OUT_OF_STOCK') {
        setFeedback('Physical stockout alert resolved with audit record. Note: Ensure physical shelf stock count is reconciled in Inventory.');
      } else {
        setFeedback('Alert notification marked resolved. Physical inventory is managed via Bay Audits.');
      }
      if (onAlertsUpdated) onAlertsUpdated();
      setTimeout(() => setFeedback(null), 4500);
    } catch (err) {
      alert(`Failed to resolve alert: ${err.message}`);
    }
  };

  const handleAcknowledgeAll = async () => {
    try {
      setLoading(true);
      const res = await acknowledgeAllAlerts();
      setFeedback(res.message || 'All active alerts acknowledged.');
      if (onAlertsUpdated) onAlertsUpdated();
      setTimeout(() => setFeedback(null), 3500);
    } catch (err) {
      alert(`Failed to acknowledge all: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleResolveAll = async () => {
    try {
      setLoading(true);
      const res = await resolveAllAlerts();
      setFeedback(res.message || 'Operational alerts resolved. Confirmed physical stockouts require inventory audit reconciliation.');
      if (onAlertsUpdated) onAlertsUpdated();
      setTimeout(() => setFeedback(null), 4500);
    } catch (err) {
      alert(`Failed to resolve all: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const filteredAlerts = (alerts || []).filter((a) => {
    if (unresolvedOnly && a.is_resolved) return false;
    if (filterSeverity !== 'ALL' && a.severity !== filterSeverity) return false;
    return true;
  });

  const getSeverityBadge = (alert) => {
    if (alert.alert_type === 'UNCONFIRMED_STOCKOUT') {
      return (
        <span className="badge badge-LOW_STOCK" title="Observation unconfirmed by second scan">
          <AlertTriangle size={12} />
          UNCONFIRMED
        </span>
      );
    }
    switch (alert.severity) {
      case 'CRITICAL':
        return (
          <span className="badge badge-OUT_OF_STOCK">
            <ShieldAlert size={12} />
            CRITICAL
          </span>
        );
      case 'WARNING':
        return (
          <span className="badge badge-LOW_STOCK">
            <AlertTriangle size={12} />
            WARNING
          </span>
        );
      default:
        return (
          <span className="badge badge-OVERSTOCKED">
            <Info size={12} />
            INFO
          </span>
        );
    }
  };

  const formatTimestamp = (isoStr) => {
    if (!isoStr) return 'Recently';
    const date = new Date(isoStr);
    return date.toLocaleString([], {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            <Bell size={22} color="#ef4444" />
            <span>Store Alerts & Stock Replenishment Dispatch</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Automated notifications for out-of-stock shelves, unconfirmed scan drops, and misplaced items.
          </p>
        </div>

        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
          <button
            className="btn btn-secondary btn-sm"
            onClick={handleAcknowledgeAll}
            disabled={loading}
          >
            <Eye size={14} />
            <span>Acknowledge All</span>
          </button>
          <button
            className="btn btn-primary btn-sm"
            onClick={handleResolveAll}
            disabled={loading}
          >
            <CheckCheck size={14} />
            <span>Resolve All</span>
          </button>
        </div>
      </div>

      {feedback && <div className="toast-success">{feedback}</div>}

      {/* Filter Bar */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.25rem', alignItems: 'center', flexWrap: 'wrap' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Filter size={15} color="#94a3b8" />
          <span style={{ fontSize: '0.85rem', color: '#94a3b8' }}>Severity:</span>
          <select
            className="form-select"
            style={{ width: 'auto', padding: '0.4rem 0.8rem' }}
            value={filterSeverity}
            onChange={(e) => setFilterSeverity(e.target.value)}
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">Critical Only</option>
            <option value="WARNING">Warning Only</option>
            <option value="INFO">Info Only</option>
          </select>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <input
            type="checkbox"
            id="unresolvedFilter"
            checked={unresolvedOnly}
            onChange={(e) => setUnresolvedOnly(e.target.checked)}
          />
          <label htmlFor="unresolvedFilter" style={{ fontSize: '0.85rem', cursor: 'pointer', color: 'var(--text-secondary)' }}>
            Show unresolved alerts only
          </label>
        </div>
      </div>

      {filteredAlerts.length === 0 ? (
        <div className="empty-state">
          <Check size={48} color="#10b981" className="empty-state-icon" />
          <div className="empty-state-title">No Unresolved Alerts</div>
          <p style={{ fontSize: '0.85rem' }}>
            No active stock breaches or misplaced items detected in the selected filter view.
          </p>
          <p style={{ fontSize: '0.75rem', color: '#64748b', marginTop: '0.35rem' }}>
            ℹ️ Note: Clearing alert notifications does not replenish physical stock. Check the Dashboard and Inventory views for verified inventory levels.
          </p>
        </div>
      ) : (
        <div className="table-responsive">
          <table className="custom-table">
            <thead>
              <tr>
                <th>Severity</th>
                <th>Location</th>
                <th>Alert Message</th>
                <th>Status</th>
                <th>Triggered Timestamp</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredAlerts.map((alert) => {
                const isPhysicalStockout = alert.alert_type === 'OUT_OF_STOCK';
                return (
                  <tr key={alert.id} style={{ opacity: alert.is_resolved ? 0.55 : 1 }}>
                    <td>{getSeverityBadge(alert)}</td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#f9a8d4' }}>
                        <MapPin size={13} color="#94a3b8" />
                        <span>{alert.shelf_location || alert.shelf_code || 'General'}</span>
                      </div>
                    </td>
                    <td>
                      <div style={{ fontWeight: alert.is_resolved ? 400 : 600 }}>
                        {alert.message}
                      </div>
                      {isPhysicalStockout && !alert.is_resolved && (
                        <div style={{ fontSize: '0.72rem', color: '#fca5a5', marginTop: '3px', fontWeight: 600 }}>
                          ⚠️ Confirmed physical stockout — Requires inventory audit reconciliation
                        </div>
                      )}
                    </td>
                    <td>
                      {alert.is_resolved ? (
                        <span className="badge" style={{ background: 'rgba(16, 185, 129, 0.2)', color: '#10b981' }}>
                          Resolved
                        </span>
                      ) : alert.is_acknowledged ? (
                        <span className="badge" style={{ background: 'rgba(245, 158, 11, 0.2)', color: '#f59e0b' }}>
                          Acknowledged
                        </span>
                      ) : (
                        <span className="badge" style={{ background: 'rgba(239, 68, 68, 0.2)', color: '#ef4444' }}>
                          Pending
                        </span>
                      )}
                    </td>
                    <td style={{ fontSize: '0.82rem', color: '#94a3b8', whiteSpace: 'nowrap' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                        <Clock size={12} />
                        <span>{formatTimestamp(alert.timestamp)}</span>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                        {!alert.is_resolved && !alert.is_acknowledged && (
                          <button
                            className="btn btn-secondary btn-sm"
                            onClick={() => handleAcknowledge(alert.id)}
                            title="Acknowledge alert without resolving it"
                          >
                            <Eye size={12} />
                            <span>Ack</span>
                          </button>
                        )}
                        {!alert.is_resolved && (
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={() => handleResolve(alert.id, alert.alert_type)}
                            title={isPhysicalStockout ? "Resolve with physical audit note" : "Mark alert resolved"}
                          >
                            <Check size={12} />
                            <span>{isPhysicalStockout ? "Audit Resolve" : "Resolve"}</span>
                          </button>
                        )}
                        {alert.is_resolved && (
                          <span style={{ fontSize: '0.78rem', color: '#64748b' }}>
                            Fixed
                          </span>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
