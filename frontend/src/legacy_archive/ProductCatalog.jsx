import React, { useState } from 'react';
import { ShoppingBag, Plus, Tag } from 'lucide-react';
import { createProduct } from '../services/api';

export default function ProductCatalog({ products, onProductAdded }) {
  const [showModal, setShowModal] = useState(false);
  const [sku, setSku] = useState('');
  const [name, setName] = useState('');
  const [category, setCategory] = useState('Beverages');
  const [price, setPrice] = useState('2.99');
  const [expectedClass, setExpectedClass] = useState('bottle');
  const [capacity, setCapacity] = useState('20');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      await createProduct({
        sku,
        name,
        category,
        price: parseFloat(price),
        expected_coco_class: expectedClass,
        standard_stock: parseInt(capacity),
        low_stock_threshold: Math.max(1, Math.round(parseInt(capacity) * 0.25)),
      });
      setShowModal(false);
      setSku('');
      setName('');
      if (onProductAdded) onProductAdded();
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || 'Failed to register product.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <ShoppingBag size={22} color="#3b82f6" />
            <span>Product Catalog & Planogram Mapping</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Products mapped to COCO detection classes for retail inventory tracking.
          </p>
        </div>

        <button 
          className="btn btn-primary btn-sm"
          onClick={() => setShowModal(true)}
        >
          <Plus size={14} />
          <span>Add Product</span>
        </button>
      </div>

      {showModal && (
        <div style={{ background: 'rgba(15, 23, 42, 0.9)', border: '1px solid var(--border-color)', borderRadius: '10px', padding: '1.25rem', marginBottom: '1.5rem' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: '1rem' }}>Register New Retail SKU</h3>
          {error && <div style={{ color: '#ef4444', marginBottom: '0.5rem', fontSize: '0.85rem' }}>{error}</div>}
          <form onSubmit={handleSubmit} style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1rem' }}>
            <div>
              <label className="form-label">SKU</label>
              <input className="form-input" required placeholder="e.g. BEV-BOT-105" value={sku} onChange={(e) => setSku(e.target.value)} />
            </div>
            <div>
              <label className="form-label">Product Name</label>
              <input className="form-input" required placeholder="e.g. Lemonade 500ml" value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div>
              <label className="form-label">Category</label>
              <input className="form-input" value={category} onChange={(e) => setCategory(e.target.value)} />
            </div>
            <div>
              <label className="form-label">Detection Class (COCO)</label>
              <select className="form-select" value={expectedClass} onChange={(e) => setExpectedClass(e.target.value)}>
                <option value="bottle">bottle</option>
                <option value="cup">cup</option>
                <option value="apple">apple</option>
                <option value="orange">orange</option>
                <option value="banana">banana</option>
                <option value="book">book</option>
                <option value="box">box</option>
              </select>
            </div>
            <div>
              <label className="form-label">Retail Price ($)</label>
              <input className="form-input" type="number" step="0.01" value={price} onChange={(e) => setPrice(e.target.value)} />
            </div>
            <div>
              <label className="form-label">Standard Stock</label>
              <input className="form-input" type="number" value={capacity} onChange={(e) => setCapacity(e.target.value)} />
            </div>
            <div style={{ gridColumn: '1 / -1', display: 'flex', gap: '0.5rem', justifyContent: 'flex-end', marginTop: '0.5rem' }}>
              <button type="button" className="btn btn-secondary btn-sm" onClick={() => setShowModal(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary btn-sm" disabled={loading}>
                {loading ? 'Saving...' : 'Save Product'}
              </button>
            </div>
          </form>
        </div>
      )}

      <table className="custom-table">
        <thead>
          <tr>
            <th>SKU</th>
            <th>Name</th>
            <th>Category</th>
            <th>Target Detection Class</th>
            <th>Unit Price</th>
            <th>Standard Capacity</th>
            <th>Low Stock Trigger</th>
          </tr>
        </thead>
        <tbody>
          {(products || []).map((p) => (
            <tr key={p.id}>
              <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#60a5fa' }}>{p.sku}</td>
              <td style={{ fontWeight: 600 }}>{p.name}</td>
              <td>{p.category}</td>
              <td>
                <span className="badge badge-NORMAL" style={{ textTransform: 'lowercase' }}>
                  <Tag size={12} style={{ display: 'inline', marginRight: 4 }} />
                  {p.expected_coco_class}
                </span>
              </td>
              <td>${p.price.toFixed(2)}</td>
              <td>{p.standard_stock} units</td>
              <td style={{ color: '#f59e0b' }}>&le; {p.low_stock_threshold} units</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
