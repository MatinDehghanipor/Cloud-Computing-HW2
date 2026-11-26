FROM python:3.12-slim

WORKDIR /

COPY . .

ENV PORT=8000
ENV DATA_DIR=/data

EXPOSE 8000

CMD ["python", "-m", "app.server"]
