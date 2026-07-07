/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // ESLint isn't configured in this scaffold; don't block the build on it.
  eslint: { ignoreDuringBuilds: true },
};

module.exports = nextConfig;
