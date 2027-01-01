import "@testing-library/jest-dom";

// Polyfill ResizeObserver for Recharts under jsdom
class MockResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = MockResizeObserver as unknown as typeof ResizeObserver;
