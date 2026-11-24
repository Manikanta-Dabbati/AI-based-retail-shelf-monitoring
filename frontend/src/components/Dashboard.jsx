import React, { useState } from 'react';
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
  Search,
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
  const [searchTerm, setSearchTerm] = useState('');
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

  const filteredInventory = (inventory || []).filter((item) => {
    const loc = (item.shelf_location || item.shelf_code || '').toLowerCase();
    const prod = (item.product_name || item.target_sku || '').toLowerCase();
    const sku = (item.product_sku || '').toLowerCase();
    const q = searchTerm.toLowerCase();
    return loc.includes(q) || prod.includes(q) || sku.includes(q);
  });

  return (
    <div>
      {/* KPI Stat Cards */}
      <div className="stat-grid">
        <StatCard
          title="TOTAL STORE PRODUCTS"
          value={totalProducts}
          subtext="10 active products across store aisles"
          icon={Package}
          color="#f472b6"
          badge="10 Shelves"
        />
        <StatCard
          title="TOTAL ITEMS ON SHELVES"
          value={totalDetected}
          subtext={`${occupancy.toFixed(1)}% storewide shelf fill level`}
          icon={Layers}
          color="#10b981"
          badge={`${occupancy.toFixed(0)}% Fill Level`}
        />
        <StatCard
          title="LOW STOCK SHELVES"
          value={lowStockCount}
          subtext="Shelves needing restock soon"
          icon={TrendingDown}
          color="#f59e0b"
          badge={lowStockCount > 0 ? "Needs Restock" : "Optimal"}
        />
        <StatCard
          title="EMPTY SHELVES"
          value={oosCount}
          subtext="Empty shelves needing immediate restock"
          icon={ShieldAlert}
          color="#ef4444"
          badge={oosCount > 0 ? "Out of Stock" : "Zero Stockouts"}
        />
      </div>

      {/* Recharts Data Visualizations */}
      <div className="charts-grid">
        {/* Left: Bar Chart of Capacity vs Stock */}
        <div className="chart-card">
          <div className="chart-title">
            <BarChart3 size={18} color="#f472b6" />
            <span>Shelf Stock vs. Physical Capacity</span>
          </div>
          <div style={{ width: '100%', height: 280 }}>
            {barChartData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={barChartData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                  <XAxis dataKey="name" stroke="var(--text-muted)" fontSize={11} tickLine={false} />
                  <YAxis stroke="var(--text-muted)" fontSize={11} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-card)',
                      borderColor: 'var(--border-color)',
                      borderRadius: '10px',
                      color: 'var(--text-primary)',
                      backdropFilter: 'blur(12px)',
                      boxShadow: 'var(--glass-shadow-hover)',
                    }}
                    itemStyle={{ color: 'var(--text-primary)' }}
                    labelStyle={{ color: 'var(--accent-color)', fontWeight: 700 }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px', color: 'var(--text-secondary)' }} />
                  <Bar dataKey="current" name="Detected Stock" fill="#f472b6" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="capacity" name="Max Capacity" fill="rgba(244, 114, 182, 0.22)" stroke="rgba(244, 114, 182, 0.45)" strokeWidth={1} radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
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
                      backgroundColor: 'var(--bg-card)',
                      borderColor: 'var(--border-color)',
                      borderRadius: '10px',
                      color: 'var(--text-primary)',
                      backdropFilter: 'blur(12px)',
                      boxShadow: 'var(--glass-shadow-hover)',
                    }}
                    itemStyle={{ color: 'var(--text-primary)' }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px', bottom: '0', color: 'var(--text-secondary)' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: 'var(--text-muted)' }}>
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
            <Package size={20} color="#f472b6" />
            <span>Store Shelves & Stock Monitoring (10 Shelves)</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap' }}>
            <div style={{ position: 'relative', width: '220px' }}>
              <Search size={14} color="var(--text-muted)" style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)' }} />
              <input
                type="text"
                placeholder="Search shelf or product..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="form-input"
                style={{ padding: '0.45rem 0.75rem 0.45rem 2rem', fontSize: '0.82rem', height: '36px' }}
              />
            </div>
            <button className="btn btn-primary btn-sm" onClick={() => onNavigateTab('detection')}>
              <span>Open Camera Scanner</span>
              <ArrowRight size={14} />
            </button>
          </div>
        </div>

        <div className="table-responsive">
          <table className="custom-table">
            <thead>
              <tr>
                <th>Shelf Name</th>
                <th>Product Name</th>
                <th>Store Stock</th>
                <th>Items on Shelf</th>
                <th>Capacity</th>
                <th>Fill Level</th>
                <th>Stock Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredInventory.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-muted)' }}>
                    No shelf bays found matching "{searchTerm}"
                  </td>
                </tr>
              ) : (
                filteredInventory.map((item) => {
                  const current = item.current_stock ?? item.detected_count ?? 0;
                  const facings = item.visible_facings ?? item.detected_count ?? current;
                  const cap = item.max_capacity ?? item.capacity ?? 20;
                  const rate = item.occupancy_rate ?? ((current / cap) * 100);
                const status = item.status || 'NORMAL';
                const location = item.shelf_location || item.shelf_code;

                return (
                  <tr key={item.id || location}>
                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#f9a8d4' }}>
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
                        Scan Shelf
                      </button>
                    </td>
                  </tr>
                );
              }))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
