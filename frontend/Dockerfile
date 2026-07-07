# MediAI web (Next.js). Dev-oriented image: installs deps and runs the dev server with hot reload.
# For production use a multi-stage build (`next build` → `next start` on a slim runtime).
FROM node:20-alpine

WORKDIR /app

COPY package.json ./
RUN npm install

COPY . .

EXPOSE 3000
CMD ["npm", "run", "dev"]
