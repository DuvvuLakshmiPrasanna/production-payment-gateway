FROM node:18-alpine

WORKDIR /app

COPY sdk/package*.json ./

RUN npm install 2>/dev/null || true

COPY sdk/ .

EXPOSE 3002

CMD ["python", "-m", "http.server", "3002"]
