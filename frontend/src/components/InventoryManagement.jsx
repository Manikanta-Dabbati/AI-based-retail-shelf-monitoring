import React, { useState } from 'react';
import {
  ShoppingBag,
  Plus,
  Edit2,
  Trash2,
  Search,
  Filter,
  Tag,
  AlertTriangle,
  X,
  Check,
  ClipboardCheck,
} from 'lucide-react';
import { createProduct, updateProduct, deleteProduct, auditInventory } from '../services/api';

const COCO_CLASS_OPTIONS = [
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

export default function InventoryManagement({ products, inventory, onDataChanged }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('ALL');

  // Modal State
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [editingProduct, setEditingProduct] = useState(null); // null = Create, object = Edit

  // Audit Modal State
  const [isAuditModalOpen, setIsAuditModalOpen] = useState(false);
  const [auditTarget, setAuditTarget] = useState(null); // { shelf_location, product_name, current_stock }
  const [auditStockCount, setAuditStockCount] = useState('10');
  const [auditorId, setAuditorId] = useState('STORE_ASSOCIATE_01');
  const [auditNotes, setAuditNotes] = useState('');

  // Form Fields
  const [sku, setSku] = useState('');
  const [name, setName] = useState('');
  const [category, setCategory] = useState('Beverages');
  const [price, setPrice] = useState('2.49');
  const [expectedClass, setExpectedClass] = useState('bottle');
  const [minThreshold, setMinThreshold] = useState('5');
  const [maxCapacity, setMaxCapacity] = useState('20');

  const [loading, setLoading] = useState(false);
  const [formError, setFormError] = useState(null);
  const [feedback, setFeedback] = useState(null);

  // Unique categories
  const categories = ['ALL', ...new Set((products || []).map((p) => p.category).filter(Boolean))];

  // Map inventory counts by product ID
  const inventoryMap = (inventory || []).reduce((acc, curr) => {
    if (curr.product_id) {
      acc[curr.product_id] = curr;
    }
    return acc;
  }, {});

  const openCreateModal = () => {
    setEditingProduct(null);
    setSku(`SKU-${Date.now().toString().slice(-4)}`);
    setName('');
    setCategory('Beverages');
    setPrice('2.49');
    setExpectedClass('bottle');
    setMinThreshold('5');
    setMaxCapacity('20');
    setFormError(null);
    setIsModalOpen(true);
  };

  const openEditModal = (product) => {
    setEditingProduct(product);
    setSku(product.sku);
    setName(product.name);
    setCategory(product.category || 'Beverages');
    setPrice(product.price?.toString() || '0.00');
    setExpectedClass(product.expected_coco_class || 'bottle');
    setMinThreshold(product.min_threshold?.toString() || '5');
    setMaxCapacity(product.max_capacity?.toString() || '20');
    setFormError(null);
    setIsModalOpen(true);
  };

  const closeModal = () => {
    setIsModalOpen(false);
    setEditingProduct(null);
    setFormError(null);
  };

  const openAuditModal = (product, invRecord) => {
    const shelf = invRecord?.shelf_location || 'SHELF-A1';
    const current = invRecord?.current_stock ?? product.standard_stock ?? 0;
    setAuditTarget({ shelf_location: shelf, product_name: product.name, current_stock: current });
    setAuditStockCount(String(current));
    setAuditorId('STORE_ASSOCIATE_01');
    setAuditNotes('');
    setFormError(null);
    setIsAuditModalOpen(true);
  };

  const closeAuditModal = () => {
    setIsAuditModalOpen(false);
    setAuditTarget(null);
    setFormError(null);
  };

  const handleSaveProduct = async (e) => {
    e.preventDefault();
    setLoading(true);
    setFormError(null);

    const payload = {
      sku: sku.trim(),
      name: name.trim(),
      category: category.trim(),
      price: parseFloat(price) || 0.0,
      expected_coco_class: expectedClass.trim().toLowerCase(),
      min_threshold: parseInt(minThreshold) || 5,
      max_capacity: parseInt(maxCapacity) || 20,
    };

    try {
      if (editingProduct) {
        await updateProduct(editingProduct.id, payload);
        setFeedback(`Product '${payload.name}' updated successfully!`);
      } else {
        await createProduct(payload);
        setFeedback(`New product '${payload.name}' registered successfully!`);
      }

      closeModal();
      if (onDataChanged) onDataChanged();
      setTimeout(() => setFeedback(null), 4000);
    } catch (err) {
      console.error(err);
      setFormError(err.message || 'Operation failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteProduct = async (product) => {
    if (!window.confirm(`Are you sure you want to delete '${product.name}' (${product.sku})?`)) {
      return;
    }

    try {
      await deleteProduct(product.id);
      setFeedback(`Product '${product.name}' was removed.`);
      if (onDataChanged) onDataChanged();
      setTimeout(() => setFeedback(null), 4000);
    } catch (err) {
      alert(`Delete error: ${err.message}`);
    }
  };

  const handleAuditSubmit = async (e) => {
    e.preventDefault();
    if (!auditTarget) return;
    setLoading(true);
    setFormError(null);

    try {
      await auditInventory({
        shelf_location: auditTarget.shelf_location,
        audited_stock: parseInt(auditStockCount) || 0,
        auditor_id: auditorId.trim() || 'STORE_ASSOCIATE_01',
        notes: auditNotes.trim() || undefined,
      });
      setFeedback(`Physical audit recorded for '${auditTarget.shelf_location}': ${auditStockCount} units!`);
      closeAuditModal();
      if (onDataChanged) onDataChanged();
      setTimeout(() => setFeedback(null), 4000);
    } catch (err) {
      console.error(err);
      setFormError(err.message || 'Audit failed.');
    } finally {
      setLoading(false);
    }
  };

  // Filtered Products
  const filteredProducts = (products || []).filter((p) => {
    const matchesCategory = categoryFilter === 'ALL' || p.category === categoryFilter;
    const matchesSearch =
      searchTerm === '' ||
      p.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.sku.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">
            <ShoppingBag size={22} color="#f472b6" />
            <span>Retail Inventory & Planogram Catalog</span>
          </h2>
          <p style={{ color: '#94a3b8', fontSize: '0.85rem' }}>
            Manage physical products, low-stock thresholds, and COCO neural detection classes.
          </p>
        </div>

        <button className="btn btn-primary btn-sm" onClick={openCreateModal}>
          <Plus size={16} />
          <span>Add New Product SKU</span>
        </button>
      </div>

      {feedback && <div className="toast-success">{feedback}</div>}

      {/* Filter and Search Bar */}
      <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem', flexWrap: 'wrap' }}>
        <div style={{ position: 'relative', flex: 1, minWidth: '240px' }}>
          <Search size={16} color="#64748b" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
          <input
            className="form-input"
            style={{ paddingLeft: '36px' }}
            placeholder="Search by product title or SKU..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
          />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <Filter size={16} color="#94a3b8" />
          <select
            className="form-select"
            style={{ width: 'auto' }}
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
          >
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Inventory Products Table */}
      <div className="table-responsive">
        <table className="custom-table">
          <thead>
            <tr>
              <th>Product Code (SKU)</th>
              <th>Product Name</th>
              <th>Category</th>
              <th>Detection Type</th>
              <th>Price</th>
              <th>Recorded Stock</th>
              <th>Low Stock Alert at</th>
              <th>Stock Condition</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredProducts.map((p) => {
              const invRecord = inventoryMap[p.id];
              const currentStock = invRecord?.current_stock ?? p.standard_stock ?? 0;
              const maxCap = invRecord?.max_capacity ?? p.max_capacity ?? 20;
              const status = invRecord?.status || (currentStock === 0 ? 'OUT_OF_STOCK' : (currentStock <= p.min_threshold ? 'LOW_STOCK' : 'NORMAL'));

              return (
                <tr key={p.id}>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#f9a8d4' }}>
                    {p.sku}
                  </td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{p.name}</div>
                    <div style={{ fontSize: '0.75rem', color: '#64748b' }}>
                      Location: {invRecord?.shelf_location || 'Assigned via Shelf'}
                    </div>
                  </td>
                  <td>{p.category}</td>
                  <td>
                    <span className="badge badge-NORMAL" style={{ textTransform: 'lowercase' }}>
                      <Tag size={12} />
                      {p.expected_coco_class}
                    </span>
                  </td>
                  <td>${p.price.toFixed(2)}</td>
                  <td style={{ fontWeight: 700 }}>
                    {currentStock} / {maxCap}
                  </td>
                  <td style={{ color: '#f59e0b', fontWeight: 600 }}>
                    &le; {p.min_threshold} units
                  </td>
                  <td>
                    <span className={`badge badge-${status}`}>
                      {status.replace(/_/g, ' ')}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap' }}>
                      <button
                        className="btn btn-secondary btn-sm"
                        title="Edit Product"
                        onClick={() => openEditModal(p)}
                      >
                        <Edit2 size={13} />
                        <span>Edit</span>
                      </button>
                      <button
                        className="btn btn-secondary btn-sm"
                        title="Physical Inventory Audit"
                        onClick={() => openAuditModal(p, invRecord)}
                      >
                        <ClipboardCheck size={13} />
                        <span>Audit</span>
                      </button>
                      <button
                        className="btn btn-danger btn-sm"
                        title="Delete Product"
                        onClick={() => handleDeleteProduct(p)}
                      >
                        <Trash2 size={13} />
                        <span>Delete</span>
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {filteredProducts.length === 0 && (
        <div className="empty-state">
          <ShoppingBag size={48} className="empty-state-icon" />
          <div className="empty-state-title">No products match criteria</div>
          <p style={{ fontSize: '0.85rem' }}>Try clearing filters or add a new SKU.</p>
        </div>
      )}

      {/* Add / Edit Product Modal */}
      {isModalOpen && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
              <h3 style={{ fontSize: '1.15rem', fontWeight: 800 }}>
                {editingProduct ? 'Edit Retail Product SKU' : 'Register New Retail Product'}
              </h3>
              <button
                type="button"
                onClick={closeModal}
                style={{ background: 'none', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={20} />
              </button>
            </div>

            {formError && <div className="toast-error">{formError}</div>}

            <form onSubmit={handleSaveProduct}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">SKU (Unique)</label>
                  <input
                    className="form-input"
                    required
                    value={sku}
                    disabled={!!editingProduct}
                    onChange={(e) => setSku(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Product Name</label>
                  <input
                    className="form-input"
                    required
                    placeholder="e.g. Lemon Lime Sparkling"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Category</label>
                  <input
                    className="form-input"
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Unit Retail Price ($)</label>
                  <input
                    className="form-input"
                    type="number"
                    step="0.01"
                    min="0"
                    required
                    value={price}
                    onChange={(e) => setPrice(e.target.value)}
                  />
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '1rem' }}>
                <div className="form-group">
                  <label className="form-label">Detection Class</label>
                  <select
                    className="form-select"
                    value={expectedClass}
                    onChange={(e) => setExpectedClass(e.target.value)}
                  >
                    {COCO_CLASS_OPTIONS.map((cls) => (
                      <option key={cls} value={cls}>
                        {cls}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Min Threshold</label>
                  <input
                    className="form-input"
                    type="number"
                    min="0"
                    required
                    value={minThreshold}
                    onChange={(e) => setMinThreshold(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label className="form-label">Max Capacity</label>
                  <input
                    className="form-input"
                    type="number"
                    min="1"
                    required
                    value={maxCapacity}
                    onChange={(e) => setMaxCapacity(e.target.value)}
                  />
                </div>
              </div>

              <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
                <button type="button" className="btn btn-secondary" onClick={closeModal}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? 'Saving...' : editingProduct ? 'Update Product' : 'Register Product'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Associate Physical Inventory Audit Modal */}
      {isAuditModalOpen && auditTarget && (
        <div className="modal-backdrop">
          <div className="modal-card">
            <div className="modal-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <ClipboardCheck size={20} color="#10b981" />
                <h3 className="modal-title">Associate Physical Inventory Audit</h3>
              </div>
              <button className="btn btn-secondary btn-sm" onClick={closeAuditModal}>
                <X size={16} />
              </button>
            </div>

            {formError && (
              <div
                style={{
                  background: 'rgba(239, 68, 68, 0.1)',
                  color: '#ef4444',
                  padding: '0.75rem',
                  borderRadius: '6px',
                  marginBottom: '1rem',
                  fontSize: '0.85rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.5rem',
                }}
              >
                <AlertTriangle size={16} />
                {formError}
              </div>
            )}

            <form onSubmit={handleAuditSubmit}>
              <div style={{ marginBottom: '1rem', fontSize: '0.85rem', color: '#94a3b8' }}>
                Performing cycle count on shelf bay <strong style={{ color: '#f9a8d4' }}>{auditTarget.shelf_location}</strong> for <strong style={{ color: 'var(--text-primary)' }}>{auditTarget.product_name}</strong>.
              </div>

              <div className="form-group">
                <label className="form-label">Physically Verified Count (Units)</label>
                <input
                  className="form-input"
                  type="number"
                  min="0"
                  required
                  value={auditStockCount}
                  onChange={(e) => setAuditStockCount(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Auditor Staff ID</label>
                <input
                  className="form-input"
                  type="text"
                  required
                  value={auditorId}
                  onChange={(e) => setAuditorId(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Audit Notes (Optional)</label>
                <textarea
                  className="form-input"
                  rows="2"
                  value={auditNotes}
                  onChange={(e) => setAuditNotes(e.target.value)}
                  placeholder="Cycle count notes or shelf condition remarks"
                />
              </div>

              <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
                <button type="button" className="btn btn-secondary" onClick={closeAuditModal}>
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? 'Submitting Audit...' : 'Confirm Physical Stock Audit'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
