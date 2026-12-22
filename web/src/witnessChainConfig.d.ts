export const RPC_URL: string;
export const CHAIN_STATE: Readonly<{ live: boolean; measured: string }>;
export function bradburyChain<T extends { id: number; rpcUrls?: { default?: { http?: readonly string[] } } }>(base: T): T;
