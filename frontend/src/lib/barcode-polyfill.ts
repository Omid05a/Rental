import { setZXingModuleOverrides } from "barcode-detector/side-effects";

// Serve the ZXing WebAssembly file from our own server instead of a CDN.
setZXingModuleOverrides({
  locateFile: (path: string, prefix: string) =>
    path.endsWith(".wasm") ? "/zxing_reader.wasm" : prefix + path,
});