import React from 'react';
import {
  Package,
  Layers,
  AlertTriangle,
  ShieldAlert,
  CheckCircle2,
  TrendingDown,
  ArrowRight,
  BarChart3,
  PieChart as PieIcon,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import StatCard from './StatCard';

const STATUS_COLORS = {
  NORMAL: '#10b981',
  LOW_STOCK: '#f59e0b',
  OUT_OF_STOCK: '#ef4444',
  OVERSTOCKED: '#06b6d4',
};

export default function Dashboard({ summary, products, inventory, onNavigateTab }) {
  const totalProducts = products?.length || summary?.monitored_products || 0;
  const totalDetected = summary?.total_units_on_shelf ?? summary?.total_items_on_shelf ?? 0;
  const oosCount = summary?.out_of_stock_count ?? summary?.out_of_stock_shelves ?? 0;
  const lowStockCount = summary?.low_stock_count ?? summary?.low_stock_shelves ?? 0;
  const occupancy = summary?.overall_occupancy_rate || 0;

  // Prepare data for BarChart: Shelf Stock vs Capacity
  const barChartData = (inventory || []).slice(0, 8).map((item) => ({
    name: item.shelf_location || item.shelf_code,
    current: item.current_stock ?? item.detected_count ?? 0,
    capacity: item.max_capacity ?? item.capacity ?? 20,
  }));

  // Prepare data for PieChart: Status distribution
  const statusCounts = (inventory || []).reduce(
    (acc, curr) => {
      const st = curr.status || 'NORMAL';
      acc[st] = (acc[st] || 0) + 1;
      return acc;
    },
    { NORMAL: 0, LOW_STOCK: 0, OUT_OF_STOCK: 0, OVERSTOCKED: 0 }
  );

  const pieChartData = [
    { name: 'Normal', value: statusCounts.NORMAL, color: STATUS_COLORS.NORMAL },
    { name: 'Low Stock', value: statusCounts.LOW_STOCK, color: STATUS_COLORS.LOW_STOCK },
    { name: 'Out of Stock', value: statusCounts.OUT_OF_STOCK, color: STATUS_COLORS.OUT_OF_STOCK },
    { name: 'Overstocked', value: statusCounts.OVERSTOCKED, color: STATUS_COLORS.OVERSTOCKED },
  ].filter((item) => item.value > 0);

  return (
    <div>
      {/* KPI Stat Cards */}
      <div className="stat-grid">
        <StatCard
          title="TOTAL CATALOG PRODUCTS"
          value={totalProducts}
          subtext="Active SKUs mapped to YOLO classes"
          icon={Package}
          color="#3b82f6"
        />
        <StatCard
          title="DETECTED ON-SHELF UNITS"
          value={totalDetected}
          subtext={`${occupancy.toFixed(1)}% storewide shelf fill rate`}
          icon={Layers}
          color="#10b981"
        />
        <StatCard
          title="LOW-STOCK PRODUCTS"
          value={lowStockCount}
          subtext="Bays below 30% minimum threshold"
          icon={TrendingDown}
          color="#f59e0b"
        />
        <StatCard
          title="OUT-OF-STOCK BAYS"
          value={oosCount}
          subtext="Critical empty shelves requiring restock"
          icon={ShieldAlert}
          color="#ef4444"
        />
      </div>

      {/* Recharts Data Visualizations */}
      <div className="charts-grid">
        {/* Left: Bar Chart of Capacity vs Stock */}
        <div className="chart-card">
          <div className="chart-title">
            <BarChart3 size={18} color="#3b82f6" />
            <span>Shelf Stock vs. Physical Capacity</span>
          </div>
          <div style={{ width: '100%', height: 280 }}>
            {barChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barChartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.06)" />
                  <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1e293b',
                      borderColor: 'rgba(255,255,255,0.1)',
                      borderRadius: '8px',
                      color: '#fff',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                  <Bar dataKey="current" name="Detected Stock" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="capacity" name="Max Capacity" fill="#334155" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#64748b' }}>
                No inventory telemetry data available
              </div>
            )}
          </div>
        </div>

        {/* Right: Pie / Donut Chart of Status Distribution */}
        <div className="chart-card">
          <div className="chart-title">
            <PieIcon size={18} color="#10b981" />
            <span>Stock Health Distribution</span>
          </div>
          <div style={{ width: '100%', height: 280, position: 'relative' }}>
            {pieChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieChartData}
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={85}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {pieChartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1e293b',
                      borderColor: 'rgba(255,255,255,0.1)',
                      borderRadius: '8px',
                      color: '#fff',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px', bottom: '0' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#64748b' }}>
                No status breakdown available
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Main Inventory Telemetry Table */}
      <div className="panel">
        <div className="panel-header">
          <div className="panel-title">
            <Package size={20} color="#3b82f6" />
            <span>Real-time Shelf Bay Planogram & Stock Audits</span>
          </div>
          <button className="btn btn-primary btn-sm" onClick={() => onNavigateTab('detection')}>
            <span>Launch Computer Vision Scanner</span>
            <ArrowRight size={14} />
          </button>
        </div>

        <div className="table-responsive">
          <table className="custom-table">
            <thead>
              <tr>
                <th>Shelf Location</th>
                <th>Assigned Product SKU</th>
                <th>Total Stock</th>
                <th>Camera Facings</th>
                <th>Capacity</th>
                <th>Fill Rate</th>
                <th>Status</th>
                <th>Quick Action</th>
              </tr>
            </thead>
            <tbody>
              {(inventory || []).map((item) => {
                const current = item.current_stock ?? item.detected_count ?? 0;
                const facings = item.visible_facings ?? item.detected_count ?? current;
                const cap = item.max_capacity ?? item.capacity ?? 20;
                const rate = item.occupancy_rate ?? ((current / cap) * 100);
                const status = item.status || 'NORMAL';
                const location = item.shelf_location || item.shelf_code;

                return (
                  <tr key={item.id || location}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#60a5fa' }}>
                      {location}
                    </td>
                    <td>
                      <div style={{ fontWeight: 600 }}>{item.product_name || item.target_sku || 'Unassigned SKU'}</div>
                      <div style={{ fontSize: '0.75rem', color: '#64748b' }}>{item.product_sku || item.target_sku || 'No SKU'}</div>
                    </td>
                    <td style={{ fontWeight: 700 }}>{current} units</td>
                    <td style={{ color: '#10b981', fontWeight: 600 }}>{facings} facings</td>
                    <td style={{ color: '#94a3b8' }}>{cap} slots</td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        <span style={{ minWidth: '38px', fontWeight: 600 }}>{rate.toFixed(0)}%</span>
                        <div className="progress-bar-container" style={{ width: '90px' }}>
                          <div
                            className="progress-bar-fill"
                            style={{
                              width: `${Math.min(rate, 100)}%`,
                              background:
                                status === 'OUT_OF_STOCK'
                                  ? '#ef4444'
                                  : status === 'LOW_STOCK' || status === 'UNCONFIRMED_STOCKOUT'
                                  ? '#f59e0b'
                                  : '#10b981',
                            }}
                          />
                        </div>
                      </div>
                    </td>
                    <td>
                      <span className={`badge badge-${status}`}>
                        {status.replace(/_/g, ' ')}
                      </span>
                    </td>
                    <td>
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={() => onNavigateTab('detection', location)}
                      >
                        Audit Bay
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
