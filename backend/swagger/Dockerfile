FROM node:22-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund && npm cache clean --force
COPY server.js openapi.js index.html ./
USER node
EXPOSE 8080
CMD ["node", "server.js"]
