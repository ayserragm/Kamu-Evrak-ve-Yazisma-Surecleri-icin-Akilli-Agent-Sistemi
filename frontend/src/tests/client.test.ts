import { describe, it, expect } from 'vitest';
import apiClient from '../api/client';

describe('API Client', () => {
  it('instantiates properly and provides HTTP methods', () => {
    expect(apiClient).toBeDefined();
    expect(typeof apiClient.get).toBe('function');
    expect(typeof apiClient.post).toBe('function');
    expect(typeof apiClient.put).toBe('function');
    expect(typeof apiClient.patch).toBe('function');
    expect(typeof apiClient.delete).toBe('function');
    expect(typeof apiClient.upload).toBe('function');
  });

  it('has axios raw instance with interceptors configured', () => {
    const raw = apiClient.getRawInstance();
    expect(raw).toBeDefined();
    expect(raw.defaults.timeout).toBe(60000);
  });
});
