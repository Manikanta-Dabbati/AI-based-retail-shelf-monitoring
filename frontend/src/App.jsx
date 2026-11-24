import React, { useState, useEffect, useCallback } from 'react';
import {
  LayoutDashboard,
  Cpu,
  Layers,
  Bell,
  History,
  Store,
  RefreshCw,
  AlertTriangle,
} from 'lucide-react';
import Navbar from './components/Navbar';
import Dashboard from './components/Dashboard';
import ProductDetection from './components/ProductDetection';
import InventoryManagement from './components/InventoryManagement';
import AlertsView from './components/AlertsView';
import DetectionHistoryView from './components/DetectionHistoryView';

import {
  getHealth,
  getInventory,
  getInventorySummary,
  getProducts,
  getAlerts,
} from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [targetLocation, setTargetLocation] = useState(null);

  // Live System State
  const [health, setHealth] = useState(null);
  const [summary, setSummary] = useState(null);
  const [inventory, setInventory] = useState([]);
  const [products, setProducts] = useState([]);
  const [alerts, setAlerts] = useState([]);

  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [globalError, setGlobalError] = useState(null);

  // Theme Management (Dark vs. White / Light)
  const [theme, setTheme] = useState(() => {
    return localStorage.getItem('retail_theme') || 'dark';
  });

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('retail_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  const loadData = useCallback(async () => {
    setSyncing(true);
    setGlobalError(null);
    try {
      const [hData, sumData, invData, prodData, alertData] = await Promise.all([
        getHealth().catch(() => ({ status: 'connecting' })),
        getInventorySummary().catch(() => null),
        getInventory().catch(() => []),
        getProducts().catch(() => []),
        getAlerts().catch(() => []),
      ]);

      setHealth(hData);
      setSummary(sumData);
      setInventory(invData);
      setProducts(prodData);
      setAlerts(alertData);
    } catch (err) {
      console.error('System synchronization error:', err);
      setGlobalError('Failed to communicate with FastAPI backend. Ensure server is running on port 8000.');
    } finally {
      setLoading(false);
      setSyncing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
    // Auto sync every 30 seconds
    const interval = setInterval(loadData, 30000);
    return () => clearInterval(interval);
  }, [loadData]);

  const handleNavigate = (tab, location = null) => {
    setActiveTab(tab);
    if (location) {
      setTargetLocation(location);
    }
  };

  const unresolvedAlertsCount = (alerts || []).filter(
    (a) => !a.is_resolved && !a.is_acknowledged
  ).length;

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      {/* Top Application Bar */}
      <Navbar
        health={health}
        alertCount={unresolvedAlertsCount}
        onRefresh={loadData}
        syncing={syncing}
        theme={theme}
        onToggleTheme={toggleTheme}
      />

      <main className="app-container" style={{ flex: 1 }}>
        {/* Navigation Tabs */}
        <div className="tabs-header">
          <button
            className={`tab-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            <LayoutDashboard size={18} />
            <span>Store Overview</span>
          </button>

          <button
            className={`tab-btn ${activeTab === 'detection' ? 'active' : ''}`}
            onClick={() => setActiveTab('detection')}
          >
            <Cpu size={18} />
            <span>Camera Scanner</span>
          </button>

          <button
            className={`tab-btn ${activeTab === 'inventory' ? 'active' : ''}`}
            onClick={() => setActiveTab('inventory')}
          >
            <Layers size={18} />
            <span>Products & Stock</span>
          </button>

          <button
            className={`tab-btn ${activeTab === 'alerts' ? 'active' : ''}`}
            onClick={() => setActiveTab('alerts')}
          >
            <Bell size={18} />
            <span>Stock Alerts</span>
            {unresolvedAlertsCount > 0 && (
              <span className="tab-badge">{unresolvedAlertsCount}</span>
            )}
          </button>

          <button
            className={`tab-btn ${activeTab === 'history' ? 'active' : ''}`}
            onClick={() => setActiveTab('history')}
          >
            <History size={18} />
            <span>Scan History</span>
          </button>
        </div>

        {globalError && (
          <div className="toast-error" style={{ marginBottom: '1.5rem' }}>
            <AlertTriangle size={18} />
            <span>{globalError}</span>
          </div>
        )}

        {/* Tab Pages */}
        {loading && !summary ? (
          <div style={{ textAlign: 'center', padding: '4.5rem', color: '#94a3b8' }}>
            Connecting to Retail Intelligence Engine...
          </div>
        ) : (
          <>
            {activeTab === 'dashboard' && (
              <Dashboard
                summary={summary}
                products={products}
                inventory={inventory}
                onNavigateTab={handleNavigate}
              />
            )}

            {activeTab === 'detection' && (
              <ProductDetection
                inventory={inventory}
                initialLocation={targetLocation}
                onDetectionComplete={loadData}
              />
            )}

            {activeTab === 'inventory' && (
              <InventoryManagement
                products={products}
                inventory={inventory}
                onDataChanged={loadData}
              />
            )}

            {activeTab === 'alerts' && (
              <AlertsView
                alerts={alerts}
                onAlertsUpdated={loadData}
              />
            )}

            {activeTab === 'history' && (
              <DetectionHistoryView />
            )}
          </>
        )}
      </main>

      <footer
        style={{
          borderTop: '1px solid var(--border-color)',
          padding: '1.25rem 2rem',
          textAlign: 'center',
          color: '#64748b',
          fontSize: '0.8rem',
          background: 'rgba(11, 17, 32, 0.95)',
        }}
      >
        AI-Based Retail Shelf Monitoring and Inventory Intelligence System • YOLOv8 • OpenCV • FastAPI • Recharts • React + Vite
      </footer>
    </div>
  );
}
