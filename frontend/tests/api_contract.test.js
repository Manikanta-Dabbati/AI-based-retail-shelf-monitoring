import { test, describe } from 'node:test';
import assert from 'node:assert/strict';
import api, {
  apiClient,
  getHealth,
  getProducts,
  getProduct,
  createProduct,
  updateProduct,
  deleteProduct,
  getInventory,
  getInventorySummary,
  auditInventory,
  getAlerts,
  getAlertsSummary,
  acknowledgeAlert,
  resolveAlert,
  acknowledgeAllAlerts,
  resolveAllAlerts,
  detectImage,
  detectVideo,
  getModelInfo,
  getDetectionHistory,
  getHistoryItem,
} from '../src/services/api.js';

describe('Frontend API Client & Contract Verification', () => {
  test('apiClient is configured with appropriate timeout for video analysis', () => {
    assert.strictEqual(apiClient.defaults.timeout, 60000, 'Axios timeout should be 60s for video processing');
    assert.strictEqual(apiClient.defaults.headers['Content-Type'], 'application/json');
  });

  test('All primary API functions are defined and exported', () => {
    const expectedFunctions = [
      getHealth,
      getProducts,
      getProduct,
      createProduct,
      updateProduct,
      deleteProduct,
      getInventory,
      getInventorySummary,
      auditInventory,
      getAlerts,
      getAlertsSummary,
      acknowledgeAlert,
      resolveAlert,
      acknowledgeAllAlerts,
      resolveAllAlerts,
      detectImage,
      detectVideo,
      getModelInfo,
      getDetectionHistory,
      getHistoryItem,
    ];

    for (const fn of expectedFunctions) {
      assert.strictEqual(typeof fn, 'function', `${fn.name} should be an exported function`);
    }
  });

  test('Default export matches named exports', () => {
    assert.strictEqual(typeof api.acknowledgeAlert, 'function');
    assert.strictEqual(typeof api.resolveAlert, 'function');
    assert.strictEqual(typeof api.acknowledgeAllAlerts, 'function');
    assert.strictEqual(typeof api.resolveAllAlerts, 'function');
    assert.strictEqual(typeof api.detectImage, 'function');
    assert.strictEqual(typeof api.detectVideo, 'function');
    assert.strictEqual(typeof api.getModelInfo, 'function');
  });
});
