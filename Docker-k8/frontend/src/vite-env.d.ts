/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** API origin when hosted separately; empty means same origin. */
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
