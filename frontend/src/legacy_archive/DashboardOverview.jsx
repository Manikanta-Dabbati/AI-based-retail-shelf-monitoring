import React from 'react';
import { Layers, AlertTriangle, CheckCircle2, TrendingDown, Package, ShieldAlert } from 'lucide-react';
import StatCard from './StatCard';

export default function DashboardOverview({ summary, onNavigateTab }) {
  if (!summary) return <div>Loading store telemetry...</div>;

  const totalShelves = summary.total_shelves || 0;
  const totalItems = summary.total_items_on_shelf || 0;
  const occupancy = summary.overall_occupancy_rate || 0;
  const oos = summary.out_of_stock_shelves || 0;
  const lowStock = summary.low_stock_shelves || 0;
  const normal = summary.normal_shelves || 0;
  const activeAlerts = summary.active_alerts || 0;

  return (
    <div>
      {/* Top Telemetry Stat Grid */}
      <div className="stat-grid">
        <StatCard
          title="OVERALL SHELF FILL RATE"
          value={`${occupancy.toFixed(1)}%`}
          subtext={`${totalItems} total items across ${totalShelves} bays`}
          icon={Layers}
          color="#3b82f6"
        />
        <StatCard
          title="OUT OF STOCK (OOS)"
          value={oos}
          subtext="Empty shelf bays requiring restock"
          icon={ShieldAlert}
          color="#ef4444"
        />
        <StatCard
          title="LOW STOCK WARNINGS"
          value={lowStock}
          subtext="Inventory below 30% capacity"
          icon={TrendingDown}
          color="#f59e0b"
        />
        <StatCard
          title="OPTIMAL / HEALTHY BAYS"
          value={normal}
          subtext="Stock level within target capacity"
          icon={CheckCircle2}
          color="#10b981"
        />
      </div>

      {/* Main Insights Panel */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <Package size={20} color="#3b82f6" />
            <span>Store Planogram & Shelf Status Overview</span>
          </div>
          <button 
            className="btn btn-primary btn-sm"
            onClick={() => onNavigateTab('scanner')}
          >
            Launch AI Scanner
          </button>
        </div>

        <div style={{ marginBottom: '1.5rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.85rem', marginBottom: '0.4rem', color: '#94a3b8' }}>
            <span>Aggregate Store Inventory Capacity</span>
            <span style={{ fontWeight: 700, color: '#f8fafc' }}>{occupancy}% Filled</span>
          </div>
          <div className="progress-bar-container" style={{ height: '12px' }}>
            <div 
              className="progress-bar-fill" 
              style={{ 
                width: `${Math.min(occupancy, 100)}%`,
                background: occupancy > 50 ? 'linear-gradient(90deg, #3b82f6, #10b981)' : 'linear-gradient(90deg, #ef4444, #f59e0b)'
              }}
            />
          </div>
        </div>

        <table className="custom-table">
          <thead>
            <tr>
              <th>Shelf Code</th>
              <th>Location</th>
              <th>Assigned Product</th>
              <th>Stock / Capacity</th>
              <th>Occupancy %</th>
              <th>Status</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {(summary.shelves || []).map((shelf) => {
              const fill = shelf.occupancy_rate || 0;
              return (
                <tr key={shelf.shelf_code}>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#60a5fa' }}>
                    {shelf.shelf_code}
                  </td>
                  <td>{shelf.aisle} • {shelf.level}</td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{shelf.product_name || shelf.target_sku || 'Unassigned'}</div>
                    <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{shelf.target_sku}</div>
                  </td>
                  <td style={{ fontWeight: 600 }}>
                    {shelf.detected_count} / {shelf.capacity}
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                      <span style={{ minWidth: '40px', fontWeight: 600 }}>{fill.toFixed(0)}%</span>
                      <div className="progress-bar-container" style={{ width: '80px', margin: 0, height: '6px' }}>
                        <div 
                          className="progress-bar-fill" 
                          style={{ 
                            width: `${Math.min(fill, 100)}%`,
                            background: fill === 0 ? '#ef4444' : fill < 30 ? '#f59e0b' : '#10b981'
                          }} 
                        />
                      </div>
                    </div>
                  </td>
                  <td>
                    <span className={`badge badge-${shelf.status}`}>
                      {shelf.status.replace(/_/g, ' ')}
                    </span>
                  </td>
                  <td>
                    <button 
                      className="btn btn-secondary btn-sm"
                      onClick={() => onNavigateTab('scanner', shelf.shelf_code)}
                    >
                      Scan Bay
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
