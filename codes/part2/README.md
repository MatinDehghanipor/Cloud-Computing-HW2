# Lab Queue Service

## Run tests
```bash
cd codes/part2
python -m pip install -r requirements-dev.txt
pytest
```

## Lint
```bash
cd codes/part2
ruff check app/ --select E,F,I
```

## Run with three replicas
```bash
cd codes/part2
cp .env.example .env   # then set APP_PORT in .env
docker compose up -d --build --scale app=3
docker compose restart nginx
```