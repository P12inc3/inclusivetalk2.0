import type { NextConfig } from "next";
import { networkInterfaces } from "node:os";

// A teacher opens localhost for microphone access. Phones need the LAN address.
const lanAddress = process.env.NODE_ENV === 'development'
  ? Object.values(networkInterfaces()).flat().find(ip =>
      ip?.family === 'IPv4' && !ip.internal && /^192\.168\./.test(ip.address))?.address
  : undefined

const nextConfig: NextConfig = {
  env: { NEXT_PUBLIC_LESSON_HOST: process.env.NEXT_PUBLIC_LESSON_HOST || lanAddress || '' },
  // Dev only: let phones/laptops on the local network open `next dev`
  // by IP (e.g. http://192.168.1.5:3000). Without this, Next blocks the
  // dev scripts for that origin and the page never becomes interactive.
  allowedDevOrigins: ["192.168.*.*", "10.*.*.*", "172.*.*.*", "*.local"],
};

export default nextConfig;
