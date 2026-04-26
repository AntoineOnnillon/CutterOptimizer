FROM node:18-alpine AS dependencies

WORKDIR /app

COPY package.json ./
RUN npm install

FROM dependencies AS development

ARG REACT_APP_API_URL=http://localhost:8000
ENV REACT_APP_API_URL=$REACT_APP_API_URL
ENV CHOKIDAR_USEPOLLING=true

COPY . .

EXPOSE 3000

CMD ["npm", "start"]

FROM dependencies AS builder

ARG REACT_APP_API_URL=http://localhost:8000
ENV REACT_APP_API_URL=$REACT_APP_API_URL

COPY . .

RUN npm run build

FROM node:18-alpine AS production

WORKDIR /app

RUN npm install -g serve

COPY --from=builder /app/build ./build

EXPOSE 3000

CMD ["serve", "-s", "build", "-l", "3000"]
