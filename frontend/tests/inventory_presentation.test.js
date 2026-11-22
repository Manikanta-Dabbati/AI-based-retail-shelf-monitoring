import { test, describe } from 'node:test';
import assert from 'node:assert/strict';
import { getPhysicalStockHealth } from '../src/utils/inventoryHealth.js';

describe('Inventory Health Presentation Decoupling', () => {
  test('Physical stock of 20/20 with visual UNCONFIRMED_STOCKOUT returns NORMAL physical health', () => {
    // When camera detects 0 facings (e.g. COCO misclassification or lighting drop),
    // physical stock of 20/20 must NOT be presented as UNCONFIRMED_STOCKOUT.
    const health = getPhysicalStockHealth(20, 20, 'UNCONFIRMED_STOCKOUT', 100.0);
    assert.strictEqual(health, 'NORMAL', 'Physical health must remain NORMAL when physical stock is 20/20');
  });

  test('Physical stock of 20/20 with visual FACINGS_EMPTY returns NORMAL physical health', () => {
    // After second consecutive zero scan, visual facings are empty but physical stock is preserved
    const health = getPhysicalStockHealth(20, 20, 'FACINGS_EMPTY', 100.0);
    assert.strictEqual(health, 'NORMAL', 'Physical health must remain NORMAL when physical stock is 20/20');
  });

  test('Genuinely empty physical stock (0 units) returns OUT_OF_STOCK', () => {
    const health = getPhysicalStockHealth(0, 20, 'OUT_OF_STOCK', 0.0);
    assert.strictEqual(health, 'OUT_OF_STOCK', '0 physical stock must report OUT_OF_STOCK');
  });

  test('Physical stock below threshold (4/20 = 20%) returns LOW_STOCK', () => {
    const health = getPhysicalStockHealth(4, 20, 'LOW_STOCK', 20.0);
    assert.strictEqual(health, 'LOW_STOCK', '4/20 physical stock must report LOW_STOCK');
  });

  test('Physical stock above 120% capacity returns OVERSTOCKED', () => {
    const health = getPhysicalStockHealth(26, 20, 'NORMAL', 130.0);
    assert.strictEqual(health, 'OVERSTOCKED', 'Physical stock exceeding capacity must report OVERSTOCKED');
  });

  test('Physical stock of 18/24 (75%) returns NORMAL', () => {
    const health = getPhysicalStockHealth(18, 24, 'NORMAL', 75.0);
    assert.strictEqual(health, 'NORMAL', 'Standard stocked shelf must report NORMAL');
  });
});
