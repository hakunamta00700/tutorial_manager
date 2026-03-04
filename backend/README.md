# Tutorial Manager Backend

## 실행

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate  
pip install uv
uv sync
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## API

- `GET /api/schema/swagger-ui/` : OpenAPI 뷰
- `POST /api/courses/`, `POST /api/cohorts/`, `POST /api/stages/`
- `POST /api/courses/{id}/bulk-import/` : 반 + 단계 자동 생성
- `GET /api/stages/{id}/access/` : 접근 가능 여부
- `POST /api/stages/{id}/start/`, `POST /api/stages/{id}/complete/`
- `POST /api/cohorts/{id}/enroll/` : 반 등록
- `GET /api/points/leaderboard/` : 포인트 랭킹 조회

## 테스트

```bash
docker compose --profile test run --rm backend-test
docker compose --profile test up --build backend-test frontend-test
```
