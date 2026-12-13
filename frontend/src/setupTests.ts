import "@testing-library/jest-dom";

const storageMap = new Map<string, string>();
const mockStorage: Storage = {
  get length() {
    return storageMap.size;
  },
  clear: () => storageMap.clear(),
  getItem: (key: string) => (storageMap.has(key) ? storageMap.get(key)! : null),
  key: (index: number) => Array.from(storageMap.keys())[index] ?? null,
  removeItem: (key: string) => {
    storageMap.delete(key);
  },
  setItem: (key: string, value: string) => {
    storageMap.set(key, String(value));
  },
};

Object.defineProperty(window, "localStorage", {
  value: mockStorage,
  configurable: true,
});
