/**
 * Utilities for evaluating physical store stock health, cleanly decoupled
 * from transient camera-facing drop anomalies and visual scan warnings.
 */

/**
 * Derives authoritative physical store stock health from trusted physical stock,
 * ensuring visual facing-drop warnings (e.g. UNCONFIRMED_STOCKOUT or FACINGS_EMPTY)
 * do not overwrite or corrupt physical inventory health when physical units exist.
 *
 * @param {number} currentStock - Trusted physical ledger stock count
 * @param {number} maxCapacity - Shelf bay physical slot capacity
 * @param {string} [inventoryStatus] - Raw shelf status from API/database
 * @param {number} [occupancyRate] - Physical occupancy rate percentage (currentStock / maxCapacity * 100)
 * @returns {string} - Authoritative physical stock health: 'OUT_OF_STOCK', 'LOW_STOCK', 'OVERSTOCKED', or 'NORMAL'
 */
export function getPhysicalStockHealth(currentStock, maxCapacity, inventoryStatus, occupancyRate) {
  if (currentStock === 0) {
    return 'OUT_OF_STOCK';
  }

  const cap = maxCapacity && maxCapacity > 0 ? maxCapacity : 20;
  const occ = occupancyRate !== undefined && occupancyRate !== null
    ? occupancyRate
    : (currentStock / cap) * 100.0;

  if (occ <= 30.0) {
    return 'LOW_STOCK';
  }

  if (occ > 120.0) {
    return 'OVERSTOCKED';
  }

  // If camera facing-drop warning was flagged (e.g. 0 facings observed on camera),
  // physical stock ledger remains fully intact and NORMAL!
  if (inventoryStatus === 'UNCONFIRMED_STOCKOUT' || inventoryStatus === 'FACINGS_EMPTY') {
    return 'NORMAL';
  }

  return inventoryStatus || 'NORMAL';
}
